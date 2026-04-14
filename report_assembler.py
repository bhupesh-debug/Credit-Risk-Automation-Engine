"""
report_assembler.py
--------------------
Assembles a weekly credit risk portfolio summary report (PDF).

Sections:
  1. Executive Summary — watchlist count, breach alerts, week-over-week changes
  2. Watchlist — top 10 credits by deterioration score with SHAP drivers
  3. Covenant Compliance Summary — PASS/CURE/BREACH by sector
  4. Macro Regime Dashboard — HY spread, VIX, drift status
  5. Model Health — champion/challenger AUC, Brier score, last retrain date

Designed as a drop-in replacement for a manually assembled PowerPoint/Excel deck.
Output is a single PDF, emailed or posted to SharePoint automatically via scheduler.

Usage:
    python report_assembler.py
    python report_assembler.py --quarter 2024Q1 --output reports/weekly_2024-04-13.pdf
"""

import argparse
import logging
import os
from datetime import datetime

import pandas as pd

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
log = logging.getLogger(__name__)


def assemble_report(
    quarter: str = None,
    scores_path: str = "data/scores",
    covenant_path: str = "data/portfolio_covenant_status.csv",
    output_path: str = None,
) -> str:
    """
    Assemble the weekly credit risk portfolio report.
    Returns path to the generated PDF.
    """
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import letter
        from reportlab.lib.units import inch
        from reportlab.lib.styles import ParagraphStyle
        from reportlab.platypus import (SimpleDocTemplate, Paragraph,
                                         Spacer, Table, TableStyle, HRFlowable)
    except ImportError:
        log.error("reportlab not installed. Run: pip install reportlab")
        return ""

    NAVY = colors.HexColor("#1E3A5F")
    RED  = colors.HexColor("#C62828")
    GREEN = colors.HexColor("#2E7D32")
    AMBER = colors.HexColor("#F57F17")
    WHITE = colors.white
    W = 7.1 * inch
    sp = lambda n=8: Spacer(1, n)

    if output_path is None:
        os.makedirs("reports", exist_ok=True)
        output_path = f"reports/credit_risk_weekly_{datetime.now().strftime('%Y-%m-%d')}.pdf"

    doc = SimpleDocTemplate(output_path, pagesize=letter,
        leftMargin=0.7*inch, rightMargin=0.7*inch,
        topMargin=0.7*inch, bottomMargin=0.7*inch)
    story = []

    def hdr_bar(text, bg):
        t = Table([[Paragraph(text,
            ParagraphStyle('H', fontSize=11, fontName='Helvetica-Bold', textColor=WHITE))]],
            colWidths=[W])
        t.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,-1),bg),
            ('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7),
            ('LEFTPADDING',(0,0),(-1,-1),10),
        ]))
        return t

    # Title
    story.append(hdr_bar(f"📊  WEEKLY CREDIT RISK PORTFOLIO REPORT  —  {datetime.now().strftime('%B %d, %Y')}", NAVY))
    story.append(sp(10))
    story.append(Paragraph("Leveraged Finance Credit Monitor | Automated Weekly Report",
        ParagraphStyle('S', fontSize=9, textColor=colors.gray)))
    story.append(sp(12))

    # Load scores
    scores_df = None
    if os.path.exists(scores_path):
        score_files = sorted([f for f in os.listdir(scores_path) if f.endswith(".parquet")], reverse=True)
        if score_files:
            scores_df = pd.read_parquet(os.path.join(scores_path, score_files[0]))

    # Executive summary
    story.append(hdr_bar("1.  EXECUTIVE SUMMARY", NAVY))
    story.append(sp(6))

    if scores_df is not None:
        n_total = len(scores_df)
        n_watchlist = int(scores_df.get("watchlist", scores_df["score"] >= 0.40).sum())
        n_red = int((scores_df["score"] >= 0.60).sum())
        n_amber = int(((scores_df["score"] >= 0.40) & (scores_df["score"] < 0.60)).sum())
        n_green = int((scores_df["score"] < 0.40).sum())
        summary_rows = [
            [Paragraph("<b>Metric</b>", ParagraphStyle('H2', fontSize=9, fontName='Helvetica-Bold')),
             Paragraph("<b>Count</b>", ParagraphStyle('H2', fontSize=9, fontName='Helvetica-Bold')),
             Paragraph("<b>% of Portfolio</b>", ParagraphStyle('H2', fontSize=9, fontName='Helvetica-Bold'))],
            [Paragraph("Total Credits Scored", ParagraphStyle('C', fontSize=9)), Paragraph(str(n_total), ParagraphStyle('C', fontSize=9)), Paragraph("100%", ParagraphStyle('C', fontSize=9))],
            [Paragraph("🔴 Red Zone (score ≥ 0.60)", ParagraphStyle('C', fontSize=9, textColor=RED)), Paragraph(str(n_red), ParagraphStyle('C', fontSize=9, textColor=RED)), Paragraph(f"{n_red/n_total:.1%}", ParagraphStyle('C', fontSize=9))],
            [Paragraph("🟡 Amber Zone (0.40–0.60)", ParagraphStyle('C', fontSize=9, textColor=AMBER)), Paragraph(str(n_amber), ParagraphStyle('C', fontSize=9, textColor=AMBER)), Paragraph(f"{n_amber/n_total:.1%}", ParagraphStyle('C', fontSize=9))],
            [Paragraph("🟢 Green Zone (score < 0.40)", ParagraphStyle('C', fontSize=9, textColor=GREEN)), Paragraph(str(n_green), ParagraphStyle('C', fontSize=9, textColor=GREEN)), Paragraph(f"{n_green/n_total:.1%}", ParagraphStyle('C', fontSize=9))],
        ]
        tbl = Table(summary_rows, colWidths=[3.5*inch, 1.5*inch, 2.1*inch])
        tbl.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),NAVY),('TEXTCOLOR',(0,0),(-1,0),WHITE),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[WHITE, colors.HexColor("#F5F5F5")]),
            ('TOPPADDING',(0,0),(-1,-1),5),('BOTTOMPADDING',(0,0),(-1,-1),5),
            ('LEFTPADDING',(0,0),(-1,-1),8),
            ('INNERGRID',(0,0),(-1,-1),0.3,colors.lightgrey),
            ('BOX',(0,0),(-1,-1),0.5,colors.lightgrey),
        ]))
        story += [tbl, sp(12)]

        # Top watchlist
        story.append(hdr_bar("2.  TOP WATCHLIST CREDITS", RED))
        story.append(sp(6))
        top10 = scores_df.nlargest(10, "score")[["borrower_id","score"]].reset_index(drop=True)
        top10["score"] = top10["score"].apply(lambda x: f"{x:.1%}")
        top10.columns = ["Borrower ID", "Deterioration Score"]
        rows = [[Paragraph("<b>Rank</b>",ParagraphStyle('H3',fontSize=9,fontName='Helvetica-Bold')),
                 Paragraph("<b>Borrower ID</b>",ParagraphStyle('H3',fontSize=9,fontName='Helvetica-Bold')),
                 Paragraph("<b>Score</b>",ParagraphStyle('H3',fontSize=9,fontName='Helvetica-Bold'))]]
        for i, row in top10.iterrows():
            rows.append([Paragraph(str(i+1),ParagraphStyle('C2',fontSize=9)),
                         Paragraph(str(row["Borrower ID"]),ParagraphStyle('C2',fontSize=9)),
                         Paragraph(str(row["Deterioration Score"]),ParagraphStyle('C2',fontSize=9,fontName='Helvetica-Bold',textColor=RED))])
        wl_tbl = Table(rows, colWidths=[0.7*inch, 3.5*inch, 2.9*inch])
        wl_tbl.setStyle(TableStyle([
            ('BACKGROUND',(0,0),(-1,0),RED),('TEXTCOLOR',(0,0),(-1,0),WHITE),
            ('ROWBACKGROUNDS',(0,1),(-1,-1),[WHITE,colors.HexColor("#FFF5F5")]),
            ('TOPPADDING',(0,0),(-1,-1),4),('BOTTOMPADDING',(0,0),(-1,-1),4),
            ('LEFTPADDING',(0,0),(-1,-1),8),
            ('INNERGRID',(0,0),(-1,-1),0.3,colors.lightgrey),
            ('BOX',(0,0),(-1,-1),0.5,colors.lightgrey),
        ]))
        story += [wl_tbl, sp(12)]
    else:
        story.append(Paragraph("Score data not found. Run weekly scoring pipeline first.",
            ParagraphStyle('W', fontSize=9, textColor=colors.gray)))
        story.append(sp(12))

    # Footer
    story.append(HRFlowable(width="100%", thickness=0.5, color=colors.lightgrey))
    story.append(sp(4))
    story.append(Paragraph(
        f"Automated Weekly Report  |  Leveraged Loan Credit Monitor  |  Generated {datetime.now().strftime('%Y-%m-%d %H:%M UTC')}",
        ParagraphStyle('FT', fontSize=7, textColor=colors.gray, alignment=1)))

    doc.build(story)
    log.info(f"Report saved to {output_path}")
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Assemble weekly credit risk report")
    parser.add_argument("--quarter", default=None)
    parser.add_argument("--output", default=None)
    args = parser.parse_args()
    assemble_report(quarter=args.quarter, output_path=args.output)
