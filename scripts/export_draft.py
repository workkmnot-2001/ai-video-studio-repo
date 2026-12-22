"""Export cut_plan.json + optional SRT/SFX/Overlay to a NEW CapCut Draft (AI_*) or universal NLE timeline (FCPXML/OTIO/EDL)."""
from __future__ import annotations

import argparse
import json
import os
import shutil
import struct
import subprocess
import sys
import time
import uuid
import xml.etree.ElementTree as ET
from pathlib import Path


def probe_media(path: Path) -> tuple[int, int, float, float]:
    """Return (width, height, fps, duration_sec). Uses defaults for audio-only files."""
    cmd = [
        "ffprobe", "-v", "error", "-show_entries",
        "stream=codec_type,width,height,r_frame_rate:format=duration",
        "-of", "json", str(path),
    ]
    data = json.loads(subprocess.check_output(cmd, text=True, encoding="utf-8", errors="replace"))
    duration = float(data.get("format", {}).get("duration", 0.0) or 0.0)
    w, h, fps = 1920, 1080, 30.0
    for st in data.get("streams", []):
        if st.get("codec_type") == "video":
            w = int(st.get("width") or 1920)
            h = int(st.get("height") or 1080)
            rate = st.get("r_frame_rate", "30/1")
            if "/" in rate:
                num, den = rate.split("/", 1)
                fps = float(num) / max(1.0, float(den))
            else:
                fps = float(rate)
            break
    return w, h, fps, duration


def parse_timed_asset(spec: str) -> tuple[Path, float]:
    """Parse 'path/to/file.ext@start_sec' (start_sec defaults to 0.0)."""
    if "@" in spec:
        path_str, t_str = spec.rsplit("@", 1)
        return Path(path_str).resolve(), float(t_str)
    return Path(spec).resolve(), 0.0


def sec_to_us(sec: float) -> int:
    return max(0, int(round(sec * 1_000_000)))


def format_tc(sec: float, fps: float) -> str:
    fps_i = max(1, int(round(fps)))
    total_frames = max(0, int(round(sec * fps_i)))
    ff = total_frames % fps_i
    total_sec = total_frames // fps_i
    ss = total_sec % 60
    mm = (total_sec // 60) % 60
    hh = total_sec // 3600
    return f"{hh:02d}:{mm:02d}:{ss:02d}:{ff:02d}"


def _read_font_display_name(font_path: Path) -> str:
    """Read Windows full font display name (nameID 4 or 1) from a local .ttf/.otf file."""
    try:
        data = font_path.read_bytes()
        num_tables = struct.unpack(">H", data[4:6])[0]
        for i in range(num_tables):
            off = 12 + i * 16
            if data[off : off + 4] == b"name":
                tbl_off = struct.unpack(">I", data[off + 8 : off + 12])[0]
                count, str_off = struct.unpack(">HH", data[tbl_off + 2 : tbl_off + 6])
                names: dict[int, str] = {}
                for j in range(count):
                    rec = tbl_off + 6 + j * 12
                    pid, eid, lid, nid, length, offset = struct.unpack(">HHHHHH", data[rec : rec + 12])
                    if nid in (1, 4) and pid == 3 and eid == 1 and lid == 1033:
                        raw = data[tbl_off + str_off + offset : tbl_off + str_off + offset + length]
                        names[nid] = raw.decode("utf-16-be", errors="ignore").strip()
                return names.get(4) or names.get(1) or font_path.stem
    except Exception:
        pass
    return font_path.stem


def parse_crop_box(spec: str | None):
    """Parse 'x0,y0,x1,y1' normalized crop box into pycapcut CropSettings."""
    import pycapcut as cc

    if not spec:
        return cc.CropSettings()
    parts = [float(x.strip()) for x in spec.split(",")]
    if len(parts) != 4:
        raise ValueError(f"Crop must be 'x0,y0,x1,y1', got: {spec}")
    x0, y0, x1, y1 = parts
    return cc.CropSettings(
        upper_left_x=x0, upper_left_y=y0,
        upper_right_x=x1, upper_right_y=y0,
        lower_left_x=x0, lower_left_y=y1,
        lower_right_x=x1, lower_right_y=y1,
    )


def export_capcut(
    plan: dict,
    name: str,
    drafts_root: Path,
    srt_path: Path | None,
    sfx_items: list[tuple[Path, float]],
    overlay_items: list[tuple[Path, float]],
    allow_replace: bool,
    *,
    aspect: str = "original",
    main_video_override: Path | None = None,
    top_video: Path | None = None,
    main_crop: str | None = None,
    top_crop: str | None = None,
    main_y: float = 0.0,
    top_y: float = 0.422,
    main_scale: float = 1.0,
    top_scale: float = 1.0,
    volume: float = 1.0,
    speed: float = 1.0,
    font_path: Path | None = None,
    sub_size: float | None = None,
    sub_y: float | None = None,
    max_line_width: float | None = None,
    sub_style: str = "plain",
    title: str | None = None,
    title_font_path: Path | None = None,
    title_size: float = 8.2,
    title_y: float = 0.78,
    title_duration: float = 0.0,
) -> Path:
    import pycapcut as cc
    import srt as srt_lib

    safe_name = name if name.startswith("AI_") else f"AI_{name}"
    source = (main_video_override or Path(plan["source"])).resolve()
    src_w, src_h, fps, src_dur_sec = probe_media(source)
    fps_int = max(1, int(round(fps)))

    use_top_track = bool((top_video and top_video.exists()) or top_crop)
    top_source = top_video.resolve() if (top_video and top_video.exists()) else source

    if aspect == "9:16":
        width, height = 1080, 1920
    else:
        width, height = src_w, src_h

    eff_sub_size = sub_size if sub_size is not None else (18.0 if aspect == "9:16" else 14.0)
    eff_sub_y = sub_y if sub_y is not None else (-0.58 if aspect == "9:16" else -0.78)
    eff_max_line_width = max_line_width if max_line_width is not None else (0.86 if aspect == "9:16" else 0.82)

    drafts_root.mkdir(parents=True, exist_ok=True)
    draft_folder = cc.DraftFolder(str(drafts_root))
    target_dir = drafts_root / safe_name
    if target_dir.exists() and not allow_replace:
        raise FileExistsError(
            f"Draft already exists: {target_dir}. Choose a new --name or pass --allow-replace (only for AI_* drafts)."
        )

    script = draft_folder.create_draft(safe_name, width, height, fps=fps_int, allow_replace=allow_replace)
    script.add_track(cc.TrackType.video, "main_video", relative_index=0)
    if use_top_track:
        script.add_track(cc.TrackType.video, "chart_top", relative_index=1)
    if overlay_items:
        script.add_track(cc.TrackType.video, "overlay_gfx", relative_index=2)
    if sfx_items:
        script.add_track(cc.TrackType.audio, "sfx_earshot")
    if srt_path and srt_path.exists():
        script.add_track(cc.TrackType.text, "subtitles_th", relative_index=0)
    if title:
        script.add_track(cc.TrackType.text, "hook_title", relative_index=1)

    # Register unique local media IDs (for CapCut Media Bin registration in draft_meta_info.json)
    local_media_registry: dict[str, dict] = {}

    def register_local_media(media_path: Path, metetype: str = "video") -> str:
        key = media_path.resolve().as_posix()
        if key in local_media_registry:
            return local_media_registry[key]["id"]
        mw, mh, _, mdur = probe_media(media_path)
        lmid = str(uuid.uuid4())
        now_s = int(time.time())
        now_us = int(time.time() * 1_000_000)
        dur_us = sec_to_us(mdur)
        local_media_registry[key] = {
            "ai_group_type": "",
            "create_time": now_s,
            "duration": dur_us,
            "enter_from": 0,
            "extra_info": media_path.name,
            "file_Path": key,
            "height": mh,
            "id": lmid,
            "import_time": now_s,
            "import_time_ms": now_us,
            "item_source": 1,
            "material_color_tag": "",
            "md5": "",
            "metetype": metetype,
            "roughcut_time_range": {"duration": dur_us, "start": 0},
            "sub_time_range": {"duration": -1, "start": -1},
            "type": 0,
            "width": mw,
        }
        return lmid

    main_lmid = register_local_media(source, "video")
    top_lmid = register_local_media(top_source, "video") if use_top_track else main_lmid

    # Map each video material_id -> (local_material_id, posix_path, has_audio)
    video_mat_links: dict[str, tuple[str, str, bool]] = {}

    # Probe duration once via a template VideoMaterial to avoid re-running MediaInfo per segment
    main_probe_mat = cc.VideoMaterial(str(source), crop_settings=parse_crop_box(main_crop))
    top_probe_mat = cc.VideoMaterial(str(top_source), crop_settings=parse_crop_box(top_crop)) if use_top_track else None

    def clone_video_material(tmpl: cc.VideoMaterial, crop_spec: str | None) -> cc.VideoMaterial:
        m = cc.VideoMaterial.__new__(cc.VideoMaterial)
        m.material_name = tmpl.material_name
        m.material_id = uuid.uuid4().hex
        m.local_material_id = ""
        m.path = tmpl.path
        m.duration = tmpl.duration
        m.width = tmpl.width
        m.height = tmpl.height
        m.material_type = tmpl.material_type
        m.crop_settings = parse_crop_box(crop_spec)
        return m

    # 1. Main non-destructive video cuts (speaker / primary audio, independent editable crop per clip)
    eff_speed = max(0.1, float(speed))
    main_clip_settings = cc.ClipSettings(scale_x=main_scale, scale_y=main_scale, transform_y=main_y)
    timeline_cursor_us = 0
    for seg in plan["keep_segments"]:
        s_us = sec_to_us(seg["start"])
        e_us = min(sec_to_us(seg["end"]), main_probe_mat.duration)
        dur_us = e_us - s_us
        if dur_us <= 0:
            continue
        target_dur_us = max(1, round(dur_us / eff_speed))
        seg_mat = clone_video_material(main_probe_mat, main_crop)
        video_mat_links[seg_mat.material_id] = (main_lmid, source.as_posix(), True)
        vs = cc.VideoSegment(
            seg_mat,
            target_timerange=cc.Timerange(timeline_cursor_us, target_dur_us),
            source_timerange=cc.Timerange(s_us, dur_us),
            speed=eff_speed,
            volume=volume,
            change_pitch=False,
            clip_settings=main_clip_settings,
        )
        script.add_segment(vs, track_name="main_video")
        timeline_cursor_us += vs.target_timerange.duration

    # 1b. Optional Split-Stack upper video track (chart / screen share, muted, independent editable crop)
    if use_top_track and top_probe_mat is not None:
        top_clip_settings = cc.ClipSettings(scale_x=top_scale, scale_y=top_scale, transform_y=top_y)
        top_cursor_us = 0
        for seg in plan["keep_segments"]:
            s_us = sec_to_us(seg["start"])
            e_us = min(sec_to_us(seg["end"]), top_probe_mat.duration)
            dur_us = e_us - s_us
            if dur_us <= 0:
                continue
            target_dur_us = max(1, round(dur_us / eff_speed))
            seg_mat = clone_video_material(top_probe_mat, top_crop)
            video_mat_links[seg_mat.material_id] = (top_lmid, top_source.as_posix(), True)
            ts_vid = cc.VideoSegment(
                seg_mat,
                target_timerange=cc.Timerange(top_cursor_us, target_dur_us),
                source_timerange=cc.Timerange(s_us, dur_us),
                speed=eff_speed,
                volume=0.0,
                change_pitch=False,
                clip_settings=top_clip_settings,
            )
            script.add_segment(ts_vid, track_name="chart_top")
            top_cursor_us += ts_vid.target_timerange.duration

    # 2. Transparent Motion Graphics overlays
    for ov_path, start_sec in overlay_items:
        if not ov_path.exists():
            continue
        ov_lmid = register_local_media(ov_path, "video")
        ov_mat = cc.VideoMaterial(str(ov_path))
        ov_dur_us = ov_mat.duration
        if ov_dur_us <= 0:
            continue
        video_mat_links[ov_mat.material_id] = (ov_lmid, ov_path.resolve().as_posix(), False)
        os_seg = cc.VideoSegment(
            ov_mat,
            target_timerange=cc.Timerange(sec_to_us(start_sec), ov_dur_us),
            source_timerange=cc.Timerange(0, ov_dur_us),
        )
        script.add_segment(os_seg, track_name="overlay_gfx")

    # 3. SFX from earshot
    for sfx_path, start_sec in sfx_items:
        if not sfx_path.exists():
            continue
        register_local_media(sfx_path, "music")
        aud_mat = cc.AudioMaterial(str(sfx_path))
        sfx_dur_us = aud_mat.duration
        if sfx_dur_us <= 0:
            continue
        as_seg = cc.AudioSegment(
            aud_mat,
            target_timerange=cc.Timerange(sec_to_us(start_sec), sfx_dur_us),
            source_timerange=cc.Timerange(0, sfx_dur_us),
        )
        script.add_segment(as_seg, track_name="sfx_earshot")

    # Track custom Windows system font bindings per text material_id
    text_font_bindings: dict[str, tuple[str | None, bool]] = {}
    sub_font_posix = font_path.resolve().as_posix() if font_path and font_path.exists() else None
    title_font_src = title_font_path if (title_font_path and title_font_path.exists()) else font_path
    title_font_posix = title_font_src.resolve().as_posix() if title_font_src and title_font_src.exists() else None

    # 4. Thai/English subtitles (independent text clips: auto_wrapping=False -> type="text", no Apply-to-all caption lock)
    if srt_path and srt_path.exists():
        subs = list(srt_lib.parse(srt_path.read_text(encoding="utf-8")))
        style = cc.TextStyle(
            size=eff_sub_size,
            color=(1.0, 1.0, 1.0),
            align=1,
            auto_wrapping=False,
            max_line_width=eff_max_line_width,
        )
        sub_border = cc.TextBorder(alpha=1.0, color=(0.0, 0.0, 0.0), width=25.0) if sub_style == "outline" else None
        sub_shadow = (
            cc.TextShadow(alpha=0.60, color=(0.0, 0.0, 0.0), diffuse=6.0, distance=4.0, angle=-45.0)
            if sub_style == "outline"
            else None
        )
        sub_bg = (
            cc.TextBackground(color="#000000", style=1, alpha=0.65, round_radius=0.25, height=0.14, width=0.14)
            if sub_style == "box"
            else None
        )
        for sub in subs:
            t_start = round(sec_to_us(sub.start.total_seconds()) / eff_speed)
            t_dur = max(100_000, round(sec_to_us((sub.end - sub.start).total_seconds()) / eff_speed))
            ts = cc.TextSegment(
                sub.content.strip(),
                timerange=cc.Timerange(t_start, t_dur),
                style=style,
                clip_settings=cc.ClipSettings(transform_y=eff_sub_y),
                border=sub_border,
                shadow=sub_shadow,
                background=sub_bg,
            )
            script.add_segment(ts, track_name="subtitles_th")
            text_font_bindings[ts.material_id] = (sub_font_posix, True)

    # 5. Optional Hook Title overlay on top safe zone
    if title and timeline_cursor_us > 0:
        t_dur_us = timeline_cursor_us if title_duration <= 0 else min(timeline_cursor_us, sec_to_us(title_duration))
        title_text = title.replace("\\n", "\n")
        title_style = cc.TextStyle(
            size=title_size,
            bold=True,
            color=(1.0, 0.92, 0.35),
            align=1,
            line_spacing=2,
            auto_wrapping=False,
            max_line_width=0.86,
        )
        title_seg = cc.TextSegment(
            title_text,
            timerange=cc.Timerange(0, t_dur_us),
            style=title_style,
            clip_settings=cc.ClipSettings(transform_y=title_y),
            border=cc.TextBorder(alpha=1.0, color=(0.0, 0.0, 0.0), width=35.0),
            shadow=cc.TextShadow(alpha=0.70, color=(0.0, 0.0, 0.0), diffuse=8.0, distance=5.0, angle=-45.0),
        )
        script.add_segment(title_seg, track_name="hook_title")
        text_font_bindings[title_seg.material_id] = (title_font_posix, True)

    script.save()

    # Post-process draft_content.json:
    # - 9:16 canvas ratio
    # - Native CapCut 10.x video material links (local_material_id, material_id="", has_audio, forward-slash path)
    # - Windows system fonts + force_apply_line_max_width
    content_path = target_dir / "draft_content.json"
    data = json.loads(content_path.read_text(encoding="utf-8"))
    if aspect == "9:16":
        data.setdefault("canvas_config", {})["ratio"] = "9:16"
        data["canvas_config"]["width"] = 1080
        data["canvas_config"]["height"] = 1920

    for vmat in data.get("materials", {}).get("videos", []):
        vid = vmat.get("id")
        if vid in video_mat_links:
            lmid, posix_path, has_aud = video_mat_links[vid]
            vmat["local_material_id"] = lmid
            vmat["material_id"] = ""
            vmat["path"] = posix_path
            vmat["has_audio"] = has_aud
            vmat["crop_ratio"] = "free"
            vmat["crop_scale"] = 1.0

    data.setdefault("config", {})["subtitle_sync"] = False
    for mat in data.get("materials", {}).get("texts", []):
        mid = mat.get("id")
        if mid not in text_font_bindings:
            continue
        f_posix, force_wrap = text_font_bindings[mid]
        mat["type"] = "text"
        if force_wrap:
            mat["force_apply_line_max_width"] = True
        try:
            cj = json.loads(mat.get("content", "{}"))
            styles = cj.get("styles", [])
            if styles and "size" in styles[0]:
                mat["font_size"] = styles[0]["size"]
            if f_posix:
                f_title = _read_font_display_name(Path(f_posix))
                mat["font_path"] = f_posix
                mat["font_title"] = f_title
                mat["font_name"] = f_title
                mat["font_category_name"] = "system"
                mat["fonts"] = [{
                    "category_id": "",
                    "category_name": "system",
                    "effect_id": "",
                    "file_uri": "",
                    "id": uuid.uuid4().hex.upper(),
                    "path": f_posix,
                    "request_id": "",
                    "resource_id": "",
                    "source_platform": 0,
                    "team_id": "",
                    "title": f_title,
                }]
                for st in styles:
                    st["font"] = {"id": "", "path": f_posix}
            mat["content"] = json.dumps(cj, ensure_ascii=False)
        except Exception:
            pass

    content_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")

    # Post-process draft_meta_info.json so imported media shows up cleanly in CapCut Media Bin
    meta_path = target_dir / "draft_meta_info.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text(encoding="utf-8"))
        now_us = int(time.time() * 1_000_000)
        meta["draft_fold_path"] = target_dir.resolve().as_posix()
        meta["draft_root_path"] = drafts_root.resolve().as_posix()
        meta["draft_name"] = safe_name
        meta["tm_draft_create"] = now_us
        meta["tm_draft_modified"] = now_us
        meta["tm_duration"] = timeline_cursor_us

        dm_list = meta.setdefault("draft_materials", [])
        type0_entry = next((x for x in dm_list if x.get("type") == 0), None)
        if type0_entry is None:
            type0_entry = {"type": 0, "value": []}
            dm_list.insert(0, type0_entry)
        type0_entry["value"] = list(local_media_registry.values())

        meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    return target_dir


def export_nle(
    plan: dict,
    name: str,
    out_dir: Path,
    srt_path: Path | None,
) -> dict[str, Path]:
    import opentimelineio as otio

    source = Path(plan["source"]).resolve()
    width, height, fps, src_dur = probe_media(source)
    fps_r = max(1.0, round(fps))
    out_dir.mkdir(parents=True, exist_ok=True)

    # 1. OpenTimelineIO (.otio)
    tl = otio.schema.Timeline(name=name)
    vtrack = otio.schema.Track(name="V1", kind=otio.schema.TrackKind.Video)
    tl.tracks.append(vtrack)
    src_ref = otio.schema.ExternalReference(
        target_url=source.as_uri(),
        available_range=otio.opentime.TimeRange(
            start_time=otio.opentime.RationalTime(0, fps_r),
            duration=otio.opentime.RationalTime(round(src_dur * fps_r), fps_r),
        ),
    )
    for idx, seg in enumerate(plan["keep_segments"], start=1):
        s_rt = otio.opentime.RationalTime(round(seg["start"] * fps_r), fps_r)
        d_rt = otio.opentime.RationalTime(max(1, round((seg["end"] - seg["start"]) * fps_r)), fps_r)
        vtrack.append(
            otio.schema.Clip(
                name=f"{source.stem}_{idx:03d}",
                media_reference=src_ref.clone(),
                source_range=otio.opentime.TimeRange(start_time=s_rt, duration=d_rt),
            )
        )
    otio_path = out_dir / f"{name}.otio"
    otio.adapters.write_to_file(tl, str(otio_path))

    # 2. FCPXML 1.9 (.fcpxml)
    fps_i = int(fps_r)
    fcpxml = ET.Element("fcpxml", version="1.9")
    res = ET.SubElement(fcpxml, "resources")
    ET.SubElement(
        res, "format", id="r1", name=f"FFVideoFormat{height}p{fps_i}",
        frameDuration=f"1/{fps_i}s", width=str(width), height=str(height),
    )
    asset = ET.SubElement(
        res, "asset", id="r2", name=source.stem, src=source.as_uri(),
        start="0s", duration=f"{round(src_dur * fps_i)}/{fps_i}s", hasVideo="1", hasAudio="1", format="r1",
    )
    ET.SubElement(asset, "media-rep", kind="original-media", src=source.as_uri())

    lib = ET.SubElement(fcpxml, "library")
    ev = ET.SubElement(lib, "event", name=name)
    proj = ET.SubElement(ev, "project", name=name)
    total_frames = sum(max(1, round((s["end"] - s["start"]) * fps_i)) for s in plan["keep_segments"])
    seq = ET.SubElement(proj, "sequence", format="r1", duration=f"{total_frames}/{fps_i}s", tcStart="0s", tcFormat="NDF")
    spine = ET.SubElement(seq, "spine")
    cursor = 0
    for idx, seg in enumerate(plan["keep_segments"], start=1):
        sf = round(seg["start"] * fps_i)
        df = max(1, round((seg["end"] - seg["start"]) * fps_i))
        ET.SubElement(
            spine, "asset-clip", name=f"{source.stem}_{idx:03d}", ref="r2",
            offset=f"{cursor}/{fps_i}s", start=f"{sf}/{fps_i}s", duration=f"{df}/{fps_i}s",
        )
        cursor += df
    fcpxml_path = out_dir / f"{name}.fcpxml"
    ET.indent(fcpxml, space="  ")
    ET.ElementTree(fcpxml).write(fcpxml_path, encoding="utf-8", xml_declaration=True)

    # 3. CMX 3600 EDL (.edl)
    edl_lines = [f"TITLE: {name}", "FCM: NON-DROP FRAME", ""]
    rec_cursor = 0.0
    for idx, seg in enumerate(plan["keep_segments"], start=1):
        dur = max(0.04, seg["end"] - seg["start"])
        edl_lines.append(
            f"{idx:03d}  AX       AA/V  C        "
            f"{format_tc(seg['start'], fps_r)} {format_tc(seg['end'], fps_r)} "
            f"{format_tc(rec_cursor, fps_r)} {format_tc(rec_cursor + dur, fps_r)}"
        )
        edl_lines.append(f"* FROM CLIP NAME: {source.name}")
        rec_cursor += dur
    edl_path = out_dir / f"{name}.edl"
    edl_path.write_text("\n".join(edl_lines) + "\n", encoding="utf-8")

    outputs = {"otio": otio_path, "fcpxml": fcpxml_path, "edl": edl_path}
    if srt_path and srt_path.exists():
        dst_srt = out_dir / f"{name}.srt"
        if dst_srt.resolve() != srt_path.resolve():
            shutil.copy2(srt_path, dst_srt)
        outputs["srt"] = dst_srt
    return outputs


def default_capcut_drafts_dir() -> Path:
    local_app = os.environ.get("LOCALAPPDATA", "")
    return Path(local_app) / "CapCut" / "User Data" / "Projects" / "com.lveditor.draft"


def main() -> int:
    parser = argparse.ArgumentParser(description="Export cut_plan.json to CapCut Draft (pyCapCut) or NLE (FCPXML/OTIO/EDL)")
    parser.add_argument("--plan", type=Path, required=True, help="Path to cut_plan.json")
    parser.add_argument("--target", choices=["capcut", "nle", "both"], required=True)
    parser.add_argument("--name", required=True, help="Project name (CapCut drafts are always prefixed with AI_)")
    parser.add_argument("--srt", type=Path, default=None, help="Optional SRT subtitle file")
    parser.add_argument("--sfx", action="append", default=[], help="SFX asset as path@start_sec (repeatable)")
    parser.add_argument("--overlay", action="append", default=[], help="Transparent overlay video as path@start_sec (repeatable)")
    parser.add_argument("--capcut-dir", type=Path, default=default_capcut_drafts_dir())
    parser.add_argument("--out-dir", type=Path, default=Path.home() / ".gemini" / "antigravity" / "scratch" / "video-studio" / "exports")
    parser.add_argument("--allow-replace", action="store_true", help="Allow replacing an existing AI_* CapCut draft")
    parser.add_argument("--aspect", choices=["original", "9:16"], default="original", help="Canvas aspect ratio")
    parser.add_argument("--main-video", type=Path, default=None, help="Optional override main video track source")
    parser.add_argument("--top-video", type=Path, default=None, help="Optional upper video track for 9:16 split-stack (muted)")
    parser.add_argument("--main-crop", default=None, help="Native editable CapCut crop for main track as 'x0,y0,x1,y1' (0..1)")
    parser.add_argument("--top-crop", default=None, help="Native editable CapCut crop for top track as 'x0,y0,x1,y1' (0..1)")
    parser.add_argument("--main-y", type=float, default=0.0, help="Main video vertical transform (-1..1)")
    parser.add_argument("--top-y", type=float, default=0.422, help="Upper video vertical transform (-1..1)")
    parser.add_argument("--main-scale", type=float, default=1.0, help="Main video scale")
    parser.add_argument("--top-scale", type=float, default=1.0, help="Upper video scale")
    parser.add_argument("--volume", type=float, default=1.0, help="Main video audio volume multiplier (e.g. 2.0 for +6dB)")
    parser.add_argument("--speed", type=float, default=1.0, help="Playback speed multiplier (e.g. 1.08), preserves pitch and resyncs subtitles")
    parser.add_argument("--font-path", type=Path, default=None, help="Local Windows font .ttf/.otf path for subtitles")
    parser.add_argument("--sub-size", type=float, default=None, help="Subtitle font size")
    parser.add_argument("--sub-y", type=float, default=None, help="Subtitle vertical position (-1..1)")
    parser.add_argument("--max-line-width", type=float, default=None, help="Max subtitle line width ratio (0..1)")
    parser.add_argument("--sub-style", choices=["plain", "outline", "box"], default="plain", help="Subtitle readability style")
    parser.add_argument("--title", default=None, help="Optional top hook title (use \\n for line breaks)")
    parser.add_argument("--title-font-path", type=Path, default=None, help="Optional local font path for hook title")
    parser.add_argument("--title-size", type=float, default=8.2, help="Hook title font size")
    parser.add_argument("--title-y", type=float, default=0.78, help="Hook title vertical position (-1..1)")
    parser.add_argument("--title-duration", type=float, default=0.0, help="Hook title duration in sec (0 = full timeline)")
    args = parser.parse_args()

    plan = json.loads(args.plan.read_text(encoding="utf-8"))
    sfx_items = [parse_timed_asset(s) for s in args.sfx]
    overlay_items = [parse_timed_asset(o) for o in args.overlay]

    if args.target in ("capcut", "both"):
        draft_dir = export_capcut(
            plan,
            args.name,
            args.capcut_dir,
            args.srt,
            sfx_items,
            overlay_items,
            args.allow_replace,
            aspect=args.aspect,
            main_video_override=args.main_video,
            top_video=args.top_video,
            main_crop=args.main_crop,
            top_crop=args.top_crop,
            main_y=args.main_y,
            top_y=args.top_y,
            main_scale=args.main_scale,
            top_scale=args.top_scale,
            volume=args.volume,
            speed=args.speed,
            font_path=args.font_path,
            sub_size=args.sub_size,
            sub_y=args.sub_y,
            max_line_width=args.max_line_width,
            sub_style=args.sub_style,
            title=args.title,
            title_font_path=args.title_font_path,
            title_size=args.title_size,
            title_y=args.title_y,
            title_duration=args.title_duration,
        )
        print(f"Created CapCut Draft: {draft_dir}")

    if args.target in ("nle", "both"):
        outs = export_nle(plan, args.name, args.out_dir / args.name, args.srt)
        for k, v in outs.items():
            print(f"Exported NLE {k.upper()}: {v}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
