from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.lib import colors
import datetime

def generate_report(summary, filename="exercise_report.pdf"):
    c    = canvas.Canvas(filename, pagesize=A4)
    W, H = A4

    # ── Header ──────────────────────────────────────────
    c.setFillColor(colors.HexColor("#1A2B4A"))
    c.rect(0, H - 80, W, 80, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 20)
    c.drawString(40, H - 45, "Elderly Exercise Monitoring Report")
    c.setFont("Helvetica", 10)
    c.drawString(40, H - 65,
                 f"Generated: {datetime.datetime.now().strftime('%d %B %Y, %H:%M')}")

    # ── Summary box ─────────────────────────────────────
    y = H - 110
    c.setFillColor(colors.HexColor("#F0F4FF"))
    c.roundRect(30, y - 80, W - 60, 80, 8, fill=True, stroke=False)
    c.setFillColor(colors.HexColor("#1A2B4A"))
    c.setFont("Helvetica-Bold", 13)
    c.drawString(50, y - 20,
                 f"Exercise:  {summary['exercise'].replace('_', ' ').title()}")
    c.setFont("Helvetica", 12)
    c.drawString(50, y - 40, f"Total Reps Detected:  {summary['reps']}")
    c.drawString(50, y - 58, f"Session Duration:     {summary['duration_sec']} seconds")

    # ── Accuracy badge ───────────────────────────────────
    acc = summary.get('avg_accuracy', 0)
    badge_color = (colors.HexColor("#27AE60") if acc >= 80 else
                   colors.HexColor("#F39C12") if acc >= 50 else
                   colors.HexColor("#E74C3C"))
    c.setFillColor(badge_color)
    c.roundRect(W - 160, y - 65, 120, 50, 10, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica-Bold", 22)
    c.drawCentredString(W - 100, y - 35, f"{acc}%")
    c.setFont("Helvetica", 9)
    c.drawCentredString(W - 100, y - 55, "Avg Accuracy")

    # ── Chart (only if demo comparison data exists) ──────
    results = summary.get("frame_results", [])
    has_demo = results and "demo_angle" in results[0]

    y -= 110

    if has_demo:
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(colors.HexColor("#1A2B4A"))
        c.drawString(40, y, "Angle Comparison: Your Angle vs Demo Angle")

        cx, cy, cw, ch = 40, y - 140, W - 80, 120
        c.setFillColor(colors.HexColor("#F8F9FA"))
        c.rect(cx, cy, cw, ch, fill=True, stroke=False)
        c.setStrokeColor(colors.HexColor("#DEE2E6"))
        c.rect(cx, cy, cw, ch, fill=False, stroke=True)

        step    = max(1, len(results) // 80)
        sampled = results[::step][:80]
        n       = len(sampled)

        all_a = ([r["user_angle"] for r in sampled] +
                 [r["demo_angle"] for r in sampled])
        mn    = max(0,   min(all_a) - 10)
        mx    = min(180, max(all_a) + 10)
        rng   = mx - mn or 1

        def px(i, a):
            x  = cx + (i / (n - 1)) * cw if n > 1 else cx
            yp = cy + ((a - mn) / rng) * ch
            return x, yp

        for color_hex, key in [("#2980B9", "demo_angle"),
                                ("#E74C3C", "user_angle")]:
            c.setStrokeColor(colors.HexColor(color_hex))
            c.setLineWidth(1.5)
            path = c.beginPath()
            for i, r in enumerate(sampled):
                x, yp = px(i, r[key])
                if i == 0:
                    path.moveTo(x, yp)
                else:
                    path.lineTo(x, yp)
            c.drawPath(path)

        # Legend
        for i, (col, lbl) in enumerate([("#2980B9", "Demo Angle"),
                                         ("#E74C3C", "Your Angle")]):
            c.setFillColor(colors.HexColor(col))
            c.rect(cx + 5 + i * 110, cy + ch - 15, 20, 8,
                   fill=True, stroke=False)
            c.setFillColor(colors.black)
            c.setFont("Helvetica", 9)
            c.drawString(cx + 30 + i * 110, cy + ch - 12, lbl)

        y -= 170

    else:
        # Web mode — show simple angle chart (user angle only)
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(colors.HexColor("#1A2B4A"))
        c.drawString(40, y, "Session Summary  (web camera mode — no demo comparison)")
        y -= 20

        c.setFont("Helvetica", 11)
        c.setFillColor(colors.HexColor("#334155"))
        c.drawString(40, y,
            f"  Reps: {summary['reps']}      Duration: {summary['duration_sec']}s")
        y -= 40

    # ── Table ────────────────────────────────────────────
    if has_demo:
        c.setFont("Helvetica-Bold", 12)
        c.setFillColor(colors.HexColor("#1A2B4A"))
        c.drawString(40, y, "Frame-by-Frame Breakdown (first 25 frames)")
        y -= 20

        headers = ["Frame", "Demo°", "Yours°", "Diff°", "Accuracy", "Status"]
        cols    = [40, 105, 185, 265, 340, 430]

        c.setFillColor(colors.HexColor("#1A2B4A"))
        c.rect(30, y - 5, W - 60, 18, fill=True, stroke=False)
        c.setFillColor(colors.white)
        c.setFont("Helvetica-Bold", 10)
        for h, x in zip(headers, cols):
            c.drawString(x, y, h)

        y -= 20
        c.setFont("Helvetica", 10)
        for i, row in enumerate(results[:25]):
            c.setFillColor(colors.HexColor("#F0F4FF") if i % 2 == 0
                           else colors.white)
            c.rect(30, y - 5, W - 60, 16, fill=True, stroke=False)
            c.setFillColor(colors.black)
            c.drawString(cols[0], y, str(row["frame"]))
            c.drawString(cols[1], y, f"{row.get('demo_angle', '-')}")
            c.drawString(cols[2], y, f"{row.get('user_angle', '-')}")
            c.drawString(cols[3], y, f"{row.get('diff', '-')}")
            c.drawString(cols[4], y, f"{row.get('accuracy', '-')}%")
            sc = (colors.HexColor("#27AE60") if row.get("status") == "correct"
                  else colors.HexColor("#E74C3C"))
            c.setFillColor(sc)
            c.drawString(cols[5], y, str(row.get("status", "-")).upper())
            y -= 16
            if y < 60:
                c.showPage()
                y = H - 60

    # ── Footer ───────────────────────────────────────────
    c.setFillColor(colors.HexColor("#1A2B4A"))
    c.rect(0, 0, W, 30, fill=True, stroke=False)
    c.setFillColor(colors.white)
    c.setFont("Helvetica", 9)
    c.drawCentredString(W / 2, 10,
        "Elderly Exercise Monitoring System  |  Powered by MediaPipe & OpenCV")
    c.save()
    print(f"\n✅ Report saved as: {filename}")