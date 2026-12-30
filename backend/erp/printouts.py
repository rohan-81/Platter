"""Present only the projected, authorized columns. No database reads in this layer."""

from collections import defaultdict
from html import escape
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter


def style_sheet(sheet, columns):
    if not columns:
        return
    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = sheet.dimensions
    sheet.sheet_view.showGridLines = False
    sheet.row_dimensions[1].height = 26
    for i, column in enumerate(sheet.columns, 1):
        width = 12
        for cell in column:
            header = cell.row == 1
            width = max(width, min(45, len(str(cell.value or "")) + 4))
            cell.alignment = Alignment(vertical="center", wrap_text=True)
            if header:
                cell.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
                cell.fill = PatternFill("solid", fgColor="006B53")
            elif cell.row % 2 == 0:
                cell.fill = PatternFill("solid", fgColor="EDF6F3")
        sheet.column_dimensions[get_column_letter(i)].width = width


def projected_html(title, cols, headers, values, summaries):
    labels = dict(zip(cols, headers))
    rows = [dict(zip(cols, map(escape, line))) for line in values]

    def table(keys, lines):
        keys = [k for k in keys if k in labels]
        header = "".join(f"<th>{escape(labels[k])}</th>" for k in keys)
        output = f"<table><thead><tr>{header}</tr></thead><tbody>"
        for line in lines:
            output += "<tr>"
            for key in keys:
                value = line.get(key, "")
                if key == "image" and value.startswith("data:image/jpeg;base64,"):
                    value = f'<img src="{value}">'
                output += f"<td>{value}</td>"
            output += "</tr>"
        return output + "</tbody></table>"

    if title in ("Invoice", "Proforma invoice", "Quotation") and rows:
        output = ""
        group = []
        for index, row in enumerate(rows):
            group.append(row)
            if index not in summaries:
                continue
            first = group[0]
            output += (
                '<section class="invoice"><h2>' + first.get("number", "") + "</h2>"
            )
            output += (
                "<p>"
                + " · ".join(first[k] for k in ["customer", "date"] if first.get(k))
                + "</p>"
            )
            output += table(["item", "guests", "price", "taxable", "tax"], group[:-1])
            output += '<div class="amounts">'
            for k in ["discount", "total", "paid", "credits", "balance"]:
                if k in labels and row.get(k):
                    output += f"<div><b>{escape(labels[k])}</b> &nbsp; ₹ {row[k]}</div>"
            output += "</div></section>"
            group = []
        return output or table(cols, rows)
    if (
        title
        in (
            "Premium menu",
            "Standee menu",
            "Table menu",
            "Counter nameplate",
            "Customer menu",
            "Image-based menu",
        )
        and rows
    ):
        output = ""
        groups = defaultdict(list)
        for line in rows:
            heading = tuple(
                line[k] for k in ("event", "date", "meal", "counter") if line.get(k)
            )
            groups[heading].append(line)
        for heading, items in groups.items():
            output += '<section class="menu"><h2>' + " · ".join(heading) + "</h2>"
            by_category = defaultdict(list)
            for line in items:
                by_category[line.get("category", "")].append(line)
            for category, lines in by_category.items():
                if category:
                    output += "<h3>" + category + "</h3>"
                for line in lines:
                    output += '<div class="dish">'
                    if line.get("image", "").startswith("data:image/jpeg;base64,"):
                        output += f'<img src="{line["image"]}"><br>'
                    output += "<b>" + line.get("dish", "") + "</b>"
                    if line.get("description"):
                        output += "<p>" + line["description"] + "</p>"
                    output += "</div>"
            output += "</section>"
        return output
    return table(cols, rows)


EXTRA_STYLE = """<style>
h1{border-bottom:2px solid #00785c;padding-bottom:8pt}
.invoice + .invoice,.menu + .menu{break-before:page}
.invoice h2{color:#183040;font-size:17pt}
.amounts{text-align:right;padding:12pt 0;break-inside:avoid}
.amounts div{padding:4pt}
.amounts div:last-child{background:#e3f6ee;color:#006b53}
.menu{text-align:center}
.menu h2{font-weight:normal;font-size:1em;color:#465968}
.menu h3{margin:18pt auto 5pt;color:#008465;break-after:avoid}
.dish{padding:5pt 0;break-inside:avoid}
.dish img{height:100px;border-radius:8px}
.dish p{font-size:0.8em;color:#465968}
tr:nth-child(even){background:#f5f8f8}
</style>"""
