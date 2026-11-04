#!/usr/bin/env python
"""Video shot analysis: metadata, per-shot metrics, key frames, contact sheet,
filmstrip, and an annotated Chinese report image.

Usage:
  python analyze_video.py --video "<path>" --out "<outdir>" [--cadence 0.5]
                          [--max-shots 40] [--no-report] [--zoom "245:0.68,0.55,0.32,0.22"]
Requires: opencv-python-headless, numpy (pillow optional for the report image).
"""
import os, sys, json, argparse
import numpy as np
import cv2


def fourcc_str(cap):
    try:
        fi = int(cap.get(cv2.CAP_PROP_FOURCC))
        return "".join(chr((fi >> (8 * i)) & 0xFF) for i in range(4)).strip()
    except Exception:
        return "?"


def analyze(video, out, cadence_s=0.5, max_shots=40):
    os.makedirs(out, exist_ok=True)
    shots_dir = os.path.join(out, "shots")
    os.makedirs(shots_dir, exist_ok=True)

    cap = cv2.VideoCapture(video)
    if not cap.isOpened():
        raise SystemExit("Cannot open video: " + video)
    fps = cap.get(cv2.CAP_PROP_FPS) or 25.0
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 0)
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fourcc = fourcc_str(cap)
    dur = n / fps if fps else 0

    blurs, brights, mads = [], [], []
    prev = None
    cadence = max(1, int(fps * cadence_s))
    contact = []
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        small = cv2.resize(frame, (160, 90))
        g = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
        gm = cv2.resize(frame, (320, 180))
        ggm = cv2.cvtColor(gm, cv2.COLOR_BGR2GRAY)
        blurs.append(float(cv2.Laplacian(ggm, cv2.CV_64F).var()))
        brights.append(float(g.mean()))
        mads.append(0.0 if prev is None else float(np.mean(np.abs(g.astype(int) - prev.astype(int)))))
        prev = g
        if idx % cadence == 0:
            contact.append((idx, frame.copy()))
        idx += 1
    cap.release()

    blurs = np.array(blurs); brights = np.array(brights); mads = np.array(mads)
    if len(mads) == 0:
        raise SystemExit("No frames decoded.")

    mad_sorted = np.sort(mads)
    hi = float(mad_sorted[int(len(mad_sorted) * 0.97)])
    cut_thresh = max(18.0, hi * 0.9)
    cuts = [i for i in range(1, len(mads)) if mads[i] > cut_thresh]
    bounds = [0] + cuts + [len(mads)]
    shots = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        s, e = a, max(a, b - 1)
        shots.append({"start_frame": s, "end_frame": e, "mid_frame": (s + e) // 2,
                      "start_t": round(s / fps, 2), "end_t": round(e / fps, 2),
                      "dur": round((e - s + 1) / fps, 2)})

    # per-shot color / exposure
    cap = cv2.VideoCapture(video)
    idx = 0
    while True:
        ok, frame = cap.read()
        if not ok:
            break
        for sh in shots:
            if sh["start_frame"] <= idx <= sh["end_frame"]:
                sm = cv2.resize(frame, (160, 90)).astype(np.float32)
                b_, g_, r_ = sm[:, :, 0].mean(), sm[:, :, 1].mean(), sm[:, :, 2].mean()
                gray = cv2.cvtColor(sm.astype(np.uint8), cv2.COLOR_BGR2GRAY)
                sh.setdefault("_b", []).append(b_)
                sh.setdefault("_r", []).append(r_)
                sh.setdefault("_lum", []).append(0.114 * b_ + 0.587 * g_ + 0.299 * r_)
                sh.setdefault("_dark", []).append(float((gray < 25).mean() * 100))
                break
        idx += 1
    cap.release()
    for sh in shots:
        sh["lum"] = round(float(np.mean(sh.get("_lum", [0]))), 1)
        sh["dark_pct"] = round(float(np.mean(sh.get("_dark", [0]))), 1)
        sh["R_over_B"] = round(float(np.mean(sh.get("_r", [1]))) / max(float(np.mean(sh.get("_b", [1]))), 1e-6), 2)
        for k in list(sh.keys()):
            if k.startswith("_"):
                del sh[k]

    # representative frames
    for k, sh in enumerate(shots[:max_shots]):
        c = cv2.VideoCapture(video)
        c.set(cv2.CAP_PROP_POS_FRAMES, sh["mid_frame"])
        ok, f = c.read(); c.release()
        if ok:
            name = f"shot_{k:02d}_f{sh['mid_frame']:05d}.jpg"
            cv2.imwrite(os.path.join(shots_dir, name), f)
            sh["img"] = name

    # contact sheet
    cols = 6
    rows = max(1, (len(contact) + cols - 1) // cols)
    tw, th = 213, 120
    sheet = np.zeros((rows * th, cols * tw, 3), dtype=np.uint8)
    for i, (fi, fr) in enumerate(contact):
        r, c = divmod(i, cols)
        sheet[r * th:(r + 1) * th, c * tw:(c + 1) * tw] = cv2.resize(fr, (tw, th))
        cv2.putText(sheet, f"{fi/fps:.1f}s", (c * tw + 4, r * th + 14),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
    cv2.imwrite(os.path.join(out, "contact_sheet.jpg"), sheet)

    # filmstrip
    want = list(range(0, n, max(1, n // 16)))
    if want[-1] != n - 1:
        want.append(n - 1)
    cw, chh = 180, 320
    fcols = 6
    frows = max(1, (len(want) + fcols - 1) // fcols)
    fs = np.zeros((frows * (chh + 22), fcols * cw, 3), dtype=np.uint8)
    c = cv2.VideoCapture(video)
    idx = 0; wi = 0
    while wi < len(want):
        ok, fr = c.read()
        if not ok:
            break
        if idx == want[wi]:
            r, cc = divmod(wi, fcols)
            y0 = r * (chh + 22)
            fs[y0:y0 + chh, cc * cw:(cc + 1) * cw] = cv2.resize(fr, (cw, chh))
            cv2.putText(fs, f"f{idx} {idx/fps:.2f}s", (cc * cw + 3, y0 + chh + 16),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 255, 255), 1)
            wi += 1
        idx += 1
    c.release()
    cv2.imwrite(os.path.join(out, "filmstrip.jpg"), fs)

    summary = {
        "fps": round(fps, 3), "frames": n, "width": w, "height": h, "fourcc": fourcc,
        "duration_s": round(dur, 2),
        "blur": {"min": round(float(blurs.min()), 1), "mean": round(float(blurs.mean()), 1),
                 "soft_pct_lt50": round(float((blurs < 50).mean() * 100), 1)},
        "brightness": {"min": round(float(brights.min()), 1), "mean": round(float(brights.mean()), 1),
                       "max": round(float(brights.max()), 1),
                       "dark_lt30": int((brights < 30).sum()), "black_lt8": int((brights < 8).sum())},
        "motion_mad": {"mean": round(float(mads.mean()), 2), "max": round(float(mads.max()), 2)},
        "cut_thresh": round(float(cut_thresh), 2), "num_shots": len(shots), "shots": shots,
    }
    with open(os.path.join(out, "summary.json"), "w", encoding="utf-8") as fp:
        json.dump(summary, fp, ensure_ascii=False, indent=2)
    return summary


def report(out, summary):
    try:
        from PIL import Image, ImageDraw, ImageFont
    except Exception:
        print("pillow not available -> skip annotated report")
        return
    shots = summary["shots"]
    if not shots:
        return

    def font(sz):
        for p in ["C:/Windows/Fonts/msyh.ttc", "C:/Windows/Fonts/simhei.ttf", "C:/Windows/Fonts/simsun.ttc"]:
            if os.path.exists(p):
                try:
                    return ImageFont.truetype(p, sz)
                except Exception:
                    pass
        return ImageFont.load_default()

    labels = ["大全景/建立", "远景", "全景", "中景", "近景", "特写", "大特写"]
    PW, IMGH = 520, 340
    W = 60 + PW * min(len(shots), 3) + 40
    y0, panel_h, stats_h = 150, 560, 150
    H = y0 + panel_h + stats_h
    canvas = Image.new("RGB", (W, H), (18, 18, 22))
    d = ImageDraw.Draw(canvas)
    f_title, f_sub, f_h, f_b, f_sm = font(34), font(20), font(23), font(18), font(17)
    d.text((30, 24), f"视频镜头分析 · {summary.get('src','')}", font=f_title, fill=(255, 255, 255))
    d.text((30, 70), f"{summary['width']}×{summary['height']} | {summary['fps']}fps | "
                     f"{summary['duration_s']}s | {summary['fourcc']} | {summary['num_shots']} 个镜头",
           font=f_sub, fill=(150, 200, 255))
    bs = summary["brightness"]
    d.text((30, 100), f"全片亮度均值 {bs['mean']}  ·  模糊帧<50 占比 {summary['blur']['soft_pct_lt50']}%  ·  "
                      f"帧间MAD均值 {summary['motion_mad']['mean']}",
           font=f_sm, fill=(150, 220, 150))

    def wrap(s, n):
        return [s[i:i + n] for i in range(0, len(s), n)] or [""]

    for i, sh in enumerate(shots[:3]):
        x = 50 + i * (PW + 10)
        d.rectangle([x, y0, x + PW, y0 + panel_h], fill=(30, 31, 38), outline=(70, 72, 84), width=2)
        p = os.path.join(out, "shots", sh.get("img", ""))
        if os.path.exists(p):
            im = Image.open(p).convert("RGB")
            sc = IMGH / im.height
            im2 = im.resize((int(im.width * sc), IMGH))
            if im2.width > PW - 20:
                im2 = im2.resize((PW - 20, int(im2.height * ((PW - 20) / im2.width))))
            canvas.paste(im2, (x + (PW - im2.width) // 2, y0 + 12))
        ty = y0 + IMGH + 36
        d.text((x + 16, ty), f"镜头 {i+1} · {sh['start_t']}–{sh['end_t']}s · {sh['dur']}s",
               font=f_h, fill=(255, 220, 120))
        d.text((x + 16, ty + 32), f"亮度 {sh['lum']} · 暗部 {sh['dark_pct']}% · R/B {sh['R_over_B']}",
               font=f_sm, fill=(150, 200, 255))
    by = y0 + panel_h + 24
    d.text((66, by + 14), "提示：数字为线索，请结合 filmstrip.jpg / shots 逐帧目视确认构图、遮挡与 AI 痕迹。",
           font=f_b, fill=(235, 200, 150))
    canvas.save(os.path.join(out, "analysis_report.jpg"), quality=90)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--video", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--cadence", type=float, default=0.5)
    ap.add_argument("--max-shots", type=int, default=40)
    ap.add_argument("--no-report", action="store_true")
    a = ap.parse_args()
    s = analyze(a.video, a.out, a.cadence, a.max_shots)
    s["src"] = os.path.basename(a.video)
    if not a.no_report:
        report(a.out, s)
    print(json.dumps({k: s[k] for k in ("width", "height", "fps", "duration_s",
                                        "fourcc", "num_shots", "blur", "brightness", "motion_mad")},
                     ensure_ascii=False))
    print("shots:", [(x["dur"], x["lum"], x["dark_pct"]) for x in s["shots"]])


if __name__ == "__main__":
    main()
