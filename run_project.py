"""Automated SQLite runner for data validation, SQL analysis, and dashboard export."""
import argparse
import csv
import html
import json
import re
import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CSV_HEADERS = [
    'Transaction ID', 'Date', 'Customer ID', 'Gender', 'Age',
    'Product Category', 'Quantity', 'Price per Unit', 'Total Amount'
]
DB_COLUMNS = [
    'transaction_id', 'sale_date', 'customer_id', 'gender', 'age',
    'product_category', 'quantity', 'unit_price', 'total_amount'
]
DASHBOARD_QUERY = """
    SELECT transaction_id,
           sale_date,
           customer_id,
           gender,
           age,
           product_category,
           quantity,
           unit_price,
           total_amount,
           SUBSTR(CAST(sale_date AS VARCHAR(10)), 1, 7) AS sales_month,
           CASE WHEN age < 25 THEN 'Under 25'
                WHEN age < 40 THEN '25-39'
                WHEN age < 55 THEN '40-54'
                ELSE '55+' END AS age_group,
           CASE WHEN total_amount >= 1000 THEN 'Large (>= 1000)'
                ELSE 'Standard (< 1000)' END AS transaction_tier
    FROM retail_sales
    ORDER BY transaction_id
"""


def load_csv_rows(csv_path):
    """Read and validate transaction records from a CSV file."""
    with csv_path.open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != CSV_HEADERS:
            raise ValueError('CSV headers do not match the expected dataset schema.')

        rows = []
        for line_number, record in enumerate(reader, start=2):
            try:
                if any(record[col] is None or not record[col].strip() for col in CSV_HEADERS):
                    raise ValueError('Missing field')

                unit_price = Decimal(record['Price per Unit'])
                total_amount = Decimal(record['Total Amount'])
                if not unit_price.is_finite() or not total_amount.is_finite():
                    raise ValueError('Invalid numeric amount')

                rows.append((
                    int(record['Transaction ID']),
                    date.fromisoformat(record['Date']).isoformat(),
                    record['Customer ID'].strip(),
                    record['Gender'].strip(),
                    int(record['Age']),
                    record['Product Category'].strip(),
                    int(record['Quantity']),
                    float(unit_price),
                    float(total_amount),
                ))
            except (ValueError, ArithmeticError) as err:
                raise ValueError(f'CSV line {line_number}: {err}') from err

        if not rows:
            raise ValueError('CSV file contains no transaction rows.')
        return rows


def save_csv(csv_path, headers, rows):
    """Save headers and rows to a UTF-8 CSV file."""
    with csv_path.open('w', newline='', encoding='utf-8') as file:
        writer = csv.writer(file)
        writer.writerow(headers)
        writer.writerows(rows)


def run_sql_files(db, filenames, output_dir):
    """Execute numbered Q01-Q13 SQL queries and export each query result to CSV."""
    reports = []
    pattern = re.compile(r'^-- (Q\d+: [^\n]+)\n(.*?);', re.M | re.S)

    for filename in filenames:
        sql_text = (ROOT / filename).read_text(encoding='utf-8')
        for match in pattern.finditer(sql_text):
            title = match.group(1)
            sql = match.group(2).strip()
            cursor = db.execute(sql)
            columns = [desc[0] for desc in cursor.description]
            result_rows = cursor.fetchall()
            reports.append((title, sql, columns, result_rows))
            save_csv(output_dir / f'{title[:3].lower()}.csv', columns, result_rows)
            print(f'PASS (execution): {title} | {len(result_rows)} result rows')

    if len(reports) != 13:
        raise RuntimeError(f'Expected 13 queries, found {len(reports)}.')
    return reports


def verify_results(reports, source_rows):
    """Verify quality checks and reconcile grouped totals with source records."""
    duplicate_rows = reports[1][3]
    missing_count = reports[2][3][0][0]
    invalid_total_count = reports[3][3][0][0]
    if duplicate_rows or missing_count != 0 or invalid_total_count != 0:
        raise ValueError('Data quality checks failed. Inspect output/q02.csv to q04.csv.')

    kpi = reports[4][3][0]
    expected_tx = len(source_rows)
    expected_customers = len({row[2] for row in source_rows})
    expected_units = sum(row[6] for row in source_rows)
    expected_sales = sum(row[8] for row in source_rows)

    assert kpi[0] == expected_tx
    assert kpi[1] == expected_customers
    assert kpi[2] == expected_units
    assert abs(kpi[3] - expected_sales) < 0.01

    # Confirm category, monthly, age-group, and category/gender totals match overall sales.
    for report_index in (5, 6, 7, 10):
        grouped_sales = sum(row[-1] for row in reports[report_index][3])
        assert abs(grouped_sales - kpi[3]) < 0.01

    # Confirm Q13 revenue vs order share reconciles with total orders and total sales.
    share_rows = reports[12][3]
    assert sum(row[1] for row in share_rows) == kpi[0]
    assert abs(sum(row[3] for row in share_rows) - kpi[3]) < 0.01
    assert abs(sum(row[2] for row in share_rows) - 100.0) < 0.1
    assert abs(sum(row[4] for row in share_rows) - 100.0) < 0.1


def fetch_dashboard_records(db):
    """Return enriched transaction objects for client-side filtering in the HTML dashboard."""
    cursor = db.execute(DASHBOARD_QUERY)
    records = []
    for row in cursor.fetchall():
        records.append({
            'month': row[9],
            'category': row[5],
            'gender': row[3],
            'ageGroup': row[10],
            'quantity': row[6],
            'totalAmount': row[8],
            'customerId': row[2],
            'sizeTier': row[11],
        })
    return records


def to_safe_json(data):
    """Serialize data for safe embedding inside an HTML <script> block."""
    return (
        json.dumps(data, separators=(',', ':'))
        .replace('<', '\\u003c')
        .replace('>', '\\u003e')
        .replace('&', '\\u0026')
    )


def render_sql_sections(reports):
    """Build collapsible HTML tables for each SQL query and its result set."""
    sections = []
    for title, sql, columns, rows in reports:
        head_cells = ''.join(f'<th>{html.escape(col)}</th>' for col in columns)
        body_rows = ''.join(
            '<tr>' + ''.join(f'<td>{html.escape(str(val))}</td>' for val in row) + '</tr>'
            for row in rows
        )
        sections.append(
            f'<details>'
            f'<summary>{html.escape(title)} — {len(rows)} result rows</summary>'
            f'<pre>{html.escape(sql)}</pre>'
            f'<div class="table-wrap"><table><thead><tr>{head_cells}</tr></thead>'
            f'<tbody>{body_rows}</tbody></table></div>'
            f'</details>'
        )
    return ''.join(sections)


def build_dashboard_html(output_path, reports, mode_label, records):
    """Write the interactive Vintage Blue & Orange HTML dashboard."""
    sql_sections_html = render_sql_sections(reports)
    records_json = to_safe_json(records)

    html_content = f'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Retail Sales &amp; Revenue Analytics</title>
<style>
  * {{ box-sizing: border-box; }}
  body {{
    font-family: Arial, Helvetica, sans-serif;
    font-size: 14px;
    line-height: 1.45;
    color: #30343B;
    background-color: #F8F7F4;
    margin: 0;
  }}
  main {{ max-width: 1120px; margin: 0 auto; padding: 20px 18px 36px; }}
  header {{
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: flex-end;
    gap: 10px;
    border-bottom: 2px solid #365B78;
    padding-bottom: 10px;
    margin-bottom: 14px;
  }}
  h1 {{ margin: 0 0 4px; font-size: 22px; color: #365B78; }}
  h2 {{ margin: 0 0 10px; font-size: 15px; color: #365B78; }}
  .subtitle {{ margin: 0; font-size: 13px; color: #30343B; }}
  .count-tag {{
    border: 1px solid #859A9B;
    background-color: #FFFFFF;
    color: #30343B;
    padding: 4px 10px;
    font-size: 12px;
    font-weight: 700;
  }}
  .note {{
    background-color: #FFFFFF;
    border: 1px solid #859A9B;
    border-left: 4px solid #D18B47;
    padding: 9px 12px;
    margin: 0 0 14px;
    font-size: 13px;
  }}
  .panel {{
    background-color: #FFFFFF;
    border: 1px solid #859A9B;
    padding: 14px;
    margin-bottom: 14px;
  }}
  .filters {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(155px, 1fr));
    gap: 10px;
    align-items: end;
  }}
  .field label {{
    display: block;
    font-size: 11px;
    font-weight: 700;
    text-transform: uppercase;
    color: #365B78;
    margin-bottom: 4px;
  }}
  .field select {{
    width: 100%;
    padding: 6px 8px;
    border: 1px solid #859A9B;
    background-color: #FFFFFF;
    color: #30343B;
    font: inherit;
  }}
  .reset-btn {{
    width: 100%;
    padding: 7px 12px;
    border: 1px solid #365B78;
    background-color: #365B78;
    color: #FFFFFF;
    font: inherit;
    font-weight: 700;
    cursor: pointer;
  }}
  .reset-btn:hover {{ background-color: #2b4961; }}
  .status-line {{ font-size: 12px; color: #30343B; margin: 0 0 12px; }}
  .kpi-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr));
    gap: 10px;
    margin-bottom: 14px;
  }}
  .kpi-card {{
    background-color: #FFFFFF;
    border: 1px solid #859A9B;
    border-top: 3px solid #365B78;
    padding: 12px;
  }}
  .kpi-card small {{ display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: #365B78; }}
  .kpi-card strong {{ display: block; font-size: 22px; margin-top: 6px; color: #30343B; }}
  .kpi-card span {{ display: block; font-size: 12px; margin-top: 4px; color: #5b626b; }}
  .insights-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 10px;
  }}
  .insight-item {{
    border: 1px solid #859A9B;
    background-color: #F8F7F4;
    padding: 10px 12px;
  }}
  .insight-item small {{ display: block; font-size: 11px; font-weight: 700; text-transform: uppercase; color: #365B78; }}
  .insight-item strong {{ display: block; font-size: 16px; margin-top: 4px; color: #30343B; }}
  .insight-item span {{ display: block; font-size: 12px; margin-top: 2px; color: #30343B; }}
  .chart-grid {{
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(320px, 1fr));
    gap: 14px;
    margin-bottom: 14px;
  }}
  .chart-grid .panel {{ margin-bottom: 0; }}
  .hint {{ font-size: 12px; font-weight: 400; color: #5b626b; }}
  .bar-row {{
    display: grid;
    grid-template-columns: 95px 1fr 118px;
    gap: 10px;
    align-items: center;
    padding: 5px 6px;
    margin: 4px 0;
    border: 1px solid transparent;
    cursor: pointer;
  }}
  .bar-row:hover {{ background-color: #F8F7F4; border-color: #859A9B; }}
  .bar-row.active {{ background-color: #F8F7F4; border-color: #365B78; }}
  .bar-label {{ font-weight: 700; font-size: 13px; }}
  .bar-track {{ background-color: #E7E5DF; height: 15px; border: 1px solid #859A9B; }}
  .bar-fill {{ height: 100%; background-color: #365B78; }}
  .bar-fill.orange {{ background-color: #D18B47; }}
  .bar-value {{ text-align: right; font-size: 12px; font-variant-numeric: tabular-nums; }}
  .bar-value small {{ display: block; color: #5b626b; font-size: 11px; }}
  .share-row {{
    padding: 6px 0;
    border-bottom: 1px solid #E7E5DF;
  }}
  .share-row:last-child {{ border-bottom: 0; }}
  .share-head {{
    display: flex;
    justify-content: space-between;
    font-size: 13px;
    margin-bottom: 4px;
  }}
  .share-bars {{ display: grid; gap: 4px; }}
  .share-line {{
    display: grid;
    grid-template-columns: 64px 1fr 56px;
    gap: 8px;
    align-items: center;
    font-size: 12px;
  }}
  .month-scroll {{ overflow-x: auto; padding-bottom: 4px; }}
  .month-chart {{
    display: grid;
    grid-auto-flow: column;
    grid-auto-columns: minmax(52px, 1fr);
    gap: 8px;
    align-items: end;
    min-height: 170px;
    padding-top: 8px;
  }}
  .month-col {{
    display: flex;
    flex-direction: column;
    align-items: center;
    padding: 4px 2px;
    border: 1px solid transparent;
    cursor: pointer;
  }}
  .month-col:hover {{ background-color: #F8F7F4; border-color: #859A9B; }}
  .month-col.active {{ background-color: #F8F7F4; border-color: #D18B47; }}
  .month-val {{ font-size: 10px; color: #30343B; margin-bottom: 4px; }}
  .month-track {{
    width: 100%;
    max-width: 34px;
    height: 112px;
    background-color: #E7E5DF;
    border: 1px solid #859A9B;
    display: flex;
    align-items: flex-end;
  }}
  .month-bar {{ width: 100%; background-color: #365B78; }}
  .month-col.active .month-bar {{ background-color: #D18B47; }}
  .month-lbl {{ font-size: 11px; font-weight: 700; margin-top: 5px; color: #30343B; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 13px; }}
  th, td {{ text-align: left; padding: 7px 10px; border-bottom: 1px solid #859A9B; }}
  th {{ font-size: 11px; text-transform: uppercase; color: #365B78; background-color: #F8F7F4; }}
  .table-wrap {{ overflow-x: auto; }}
  details {{
    background-color: #FFFFFF;
    border: 1px solid #859A9B;
    padding: 10px 14px;
    margin-bottom: 8px;
  }}
  summary {{ cursor: pointer; font-weight: 700; color: #365B78; }}
  pre {{
    white-space: pre-wrap;
    background-color: #F8F7F4;
    border: 1px solid #859A9B;
    padding: 10px;
    font-size: 12px;
    overflow-x: auto;
  }}
  .section-heading {{ margin: 20px 0 10px; font-size: 16px; color: #365B78; }}
  footer {{ margin-top: 20px; font-size: 12px; color: #5b626b; }}
</style>
</head>
<body>
<main>
  <header>
    <div>
      <h1>Retail Sales &amp; Revenue Analytics</h1>
      <p class="subtitle">SQLite Execution Report | {html.escape(mode_label)} | All {len(reports)} SQL queries passed</p>
    </div>
    <span class="count-tag" id="row-counter">Showing all rows</span>
  </header>

  <p class="note">Fictional Kaggle retail transactions (currency is unspecified in the source). Filters below recalculate KPIs, charts, and data insights directly from the validated dataset.</p>

  <section class="panel filters" aria-label="Dashboard filters">
    <div class="field">
      <label for="filter-category">Product Category</label>
      <select id="filter-category"><option value="">All Categories</option></select>
    </div>
    <div class="field">
      <label for="filter-gender">Gender</label>
      <select id="filter-gender"><option value="">All Genders</option></select>
    </div>
    <div class="field">
      <label for="filter-age">Age Group</label>
      <select id="filter-age"><option value="">All Age Groups</option></select>
    </div>
    <div class="field">
      <label for="filter-month">Sales Month</label>
      <select id="filter-month"><option value="">All Months</option></select>
    </div>
    <div class="field">
      <label for="filter-tier">Transaction Size</label>
      <select id="filter-tier"><option value="">All Sizes</option></select>
    </div>
    <div class="field">
      <button type="button" class="reset-btn" id="reset-filters">Reset Filters</button>
    </div>
  </section>

  <p class="status-line" id="filter-status">No active filters. Select any dropdown or click a chart bar to filter.</p>

  <div class="kpi-grid" id="kpi-cards"></div>

  <section class="panel">
    <h2>What the Data Tells Us</h2>
    <div class="insights-grid" id="data-insights"></div>
  </section>

  <div class="chart-grid">
    <section class="panel">
      <h2>Sales by Category <span class="hint">(click bar to filter)</span></h2>
      <div id="category-chart"></div>
    </section>
    <section class="panel">
      <h2>Sales by Age Group <span class="hint">(click bar to filter)</span></h2>
      <div id="age-chart"></div>
    </section>
  </div>

  <section class="panel">
    <h2>Revenue vs. Order Share by Category</h2>
    <div id="share-chart"></div>
  </section>

  <section class="panel">
    <h2>Monthly Sales Trend <span class="hint">(click month to filter)</span></h2>
    <div class="month-scroll">
      <div class="month-chart" id="month-chart"></div>
    </div>
  </section>

  <section class="panel">
    <h2>Category &amp; Gender Breakdown</h2>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>Product Category</th><th>Gender</th><th>Transactions</th><th>Total Sales</th></tr>
        </thead>
        <tbody id="category-gender-body"></tbody>
      </table>
    </div>
  </section>

  <h2 class="section-heading">SQL Queries &amp; Outputs (Unfiltered SQLite Results)</h2>
  {sql_sections_html}

  <footer>Dataset: Mohammad Talib (Kaggle Retail Sales Dataset, CC0). Validated with 01_schema.sql, 02_quality_checks.sql, and 03_sales_analysis.sql.</footer>
</main>
<script>
const RECORDS = {records_json};
const AGE_BANDS = ['Under 25', '25-39', '40-54', '55+'];
const filters = {{ category: '', gender: '', ageGroup: '', month: '', sizeTier: '' }};

function uniqueValues(field, preferredOrder) {{
  const found = Array.from(new Set(RECORDS.map(row => row[field])));
  if (preferredOrder) {{
    return preferredOrder.filter(item => found.includes(item));
  }}
  return found.sort();
}}

const categories = uniqueValues('category');
const genders = uniqueValues('gender');
const ageGroups = uniqueValues('ageGroup', AGE_BANDS);
const months = uniqueValues('month');
const sizeTiers = uniqueValues('sizeTier');
const overallSales = RECORDS.reduce((sum, row) => sum + row.totalAmount, 0);

function escapeHtml(text) {{
  const map = {{ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }};
  return String(text).replace(/[&<>"']/g, ch => map[ch]);
}}

function formatInt(value) {{
  return new Intl.NumberFormat('en-US').format(value);
}}

function formatAmount(value, forceDecimals) {{
  const decimals = forceDecimals || !Number.isInteger(value) ? 2 : 0;
  return new Intl.NumberFormat('en-US', {{
    minimumFractionDigits: decimals,
    maximumFractionDigits: 2
  }}).format(value);
}}

function formatShort(value) {{
  return value >= 1000 ? (value / 1000).toFixed(1) + 'k' : String(Math.round(value));
}}

function fillDropdown(selectId, values) {{
  const select = document.getElementById(selectId);
  values.forEach(val => {{
    const option = document.createElement('option');
    option.value = val;
    option.textContent = val;
    select.appendChild(option);
  }});
}}

fillDropdown('filter-category', categories);
fillDropdown('filter-gender', genders);
fillDropdown('filter-age', ageGroups);
fillDropdown('filter-month', months);
fillDropdown('filter-tier', sizeTiers);

function syncDropdowns() {{
  document.getElementById('filter-category').value = filters.category;
  document.getElementById('filter-gender').value = filters.gender;
  document.getElementById('filter-age').value = filters.ageGroup;
  document.getElementById('filter-month').value = filters.month;
  document.getElementById('filter-tier').value = filters.sizeTier;
}}

function toggleFilter(key, value) {{
  filters[key] = filters[key] === value ? '' : value;
  syncDropdowns();
  updateDashboard();
}}

function summarizeByField(rows, keys, field) {{
  return keys.map(key => {{
    const matching = rows.filter(row => row[field] === key);
    const sales = matching.reduce((sum, row) => sum + row.totalAmount, 0);
    const tx = matching.length;
    return {{ key, tx, sales, avg: tx ? sales / tx : 0 }};
  }});
}}

function renderHorizontalBars(containerId, groups, activeKey, filterKey, fillClass) {{
  const maxSales = Math.max(...groups.map(item => item.sales), 1);
  const container = document.getElementById(containerId);
  container.innerHTML = groups.map(item => {{
    const widthPct = (100 * item.sales / maxSales).toFixed(2);
    const sharePct = overallSales ? (100 * item.sales / overallSales).toFixed(1) : '0.0';
    const activeClass = activeKey === item.key ? 'bar-row active' : 'bar-row';
    return `<div class="${{activeClass}}" data-value="${{escapeHtml(item.key)}}">
      <span class="bar-label">${{escapeHtml(item.key)}}</span>
      <div class="bar-track"><div class="bar-fill ${{fillClass}}" style="width:${{widthPct}}%"></div></div>
      <span class="bar-value">${{formatAmount(item.sales, true)}}<small>${{formatInt(item.tx)}} tx (${{sharePct}}%)</small></span>
    </div>`;
  }}).join('');

  container.querySelectorAll('.bar-row').forEach(rowEl => {{
    rowEl.addEventListener('click', () => toggleFilter(filterKey, rowEl.dataset.value));
  }});
}}

function renderInsights(categoryStats, totalTx, totalSales) {{
  const nonEmpty = categoryStats.filter(item => item.tx > 0);
  const container = document.getElementById('data-insights');
  if (!nonEmpty.length) {{
    container.innerHTML = '<div class="insight-item"><small>No Matching Data</small><strong>No transactions match current filters</strong><span>Try resetting one or more filters.</span></div>';
    return;
  }}

  const topRevenue = [...nonEmpty].sort((a, b) => b.sales - a.sales || a.key.localeCompare(b.key))[0];
  const mostPopular = [...nonEmpty].sort((a, b) => b.tx - a.tx || a.key.localeCompare(b.key))[0];
  const highestAvg = [...nonEmpty].sort((a, b) => b.avg - a.avg || a.key.localeCompare(b.key))[0];

  const revShare = totalSales ? (100 * topRevenue.sales / totalSales).toFixed(2) : '0.00';
  const orderShare = totalTx ? (100 * mostPopular.tx / totalTx).toFixed(2) : '0.00';

  const findings = [
    {{
      title: 'Highest-Revenue Category',
      name: topRevenue.key,
      detail: `${{formatAmount(topRevenue.sales, false)}} total sales (${{revShare}}% of filtered revenue)`
    }},
    {{
      title: 'Most Popular Category',
      name: mostPopular.key,
      detail: `${{formatInt(mostPopular.tx)}} orders (${{orderShare}}% of filtered orders)`
    }},
    {{
      title: 'Highest Average Purchase',
      name: highestAvg.key,
      detail: `${{formatAmount(highestAvg.avg, true)}} average order value`
    }}
  ];

  container.innerHTML = findings.map(item =>
    `<div class="insight-item"><small>${{item.title}}</small><strong>${{escapeHtml(item.name)}}</strong><span>${{item.detail}}</span></div>`
  ).join('');
}}

function renderShareComparison(categoryStats, totalTx, totalSales) {{
  const container = document.getElementById('share-chart');
  container.innerHTML = categoryStats.map(item => {{
    const orderPct = totalTx ? (100 * item.tx / totalTx) : 0;
    const revenuePct = totalSales ? (100 * item.sales / totalSales) : 0;
    return `<div class="share-row">
      <div class="share-head">
        <strong>${{escapeHtml(item.key)}}</strong>
        <span>${{formatInt(item.tx)}} orders | ${{formatAmount(item.sales, false)}} sales</span>
      </div>
      <div class="share-bars">
        <div class="share-line">
          <span>Order %</span>
          <div class="bar-track"><div class="bar-fill" style="width:${{orderPct.toFixed(2)}}%"></div></div>
          <span>${{orderPct.toFixed(2)}}%</span>
        </div>
        <div class="share-line">
          <span>Revenue %</span>
          <div class="bar-track"><div class="bar-fill orange" style="width:${{revenuePct.toFixed(2)}}%"></div></div>
          <span>${{revenuePct.toFixed(2)}}%</span>
        </div>
      </div>
    </div>`;
  }}).join('');
}}

function updateDashboard() {{
  const filtered = RECORDS.filter(row =>
    (!filters.category || row.category === filters.category) &&
    (!filters.gender || row.gender === filters.gender) &&
    (!filters.ageGroup || row.ageGroup === filters.ageGroup) &&
    (!filters.month || row.month === filters.month) &&
    (!filters.sizeTier || row.sizeTier === filters.sizeTier)
  );

  const txCount = filtered.length;
  const customerCount = new Set(filtered.map(row => row.customerId)).size;
  const unitsSold = filtered.reduce((sum, row) => sum + row.quantity, 0);
  const totalSales = filtered.reduce((sum, row) => sum + row.totalAmount, 0);
  const avgOrder = txCount ? totalSales / txCount : 0;
  const shareOfTotal = overallSales ? (100 * totalSales / overallSales).toFixed(1) : '0.0';

  document.getElementById('row-counter').textContent = `Showing ${{formatInt(txCount)}} of ${{formatInt(RECORDS.length)}} rows`;

  const activeText = [
    filters.category && `Category: ${{filters.category}}`,
    filters.gender && `Gender: ${{filters.gender}}`,
    filters.ageGroup && `Age Group: ${{filters.ageGroup}}`,
    filters.month && `Month: ${{filters.month}}`,
    filters.sizeTier && `Size: ${{filters.sizeTier}}`
  ].filter(Boolean);

  document.getElementById('filter-status').textContent = activeText.length
    ? `Active filters: ${{activeText.join(' | ')}} (${{shareOfTotal}}% of overall sales)`
    : 'No active filters. Select any dropdown or click a chart bar to filter.';

  const kpis = [
    ['Transactions', formatInt(txCount), `${{shareOfTotal}}% of overall sales`],
    ['Customers', formatInt(customerCount), 'Distinct customer IDs'],
    ['Units Sold', formatInt(unitsSold), txCount ? `${{(unitsSold / txCount).toFixed(2)}} avg units/order` : '0.00 avg units/order'],
    ['Total Sales', formatAmount(totalSales, false), 'Unspecified currency'],
    ['Average Transaction', formatAmount(avgOrder, true), 'Total sales / transactions']
  ];
  document.getElementById('kpi-cards').innerHTML = kpis.map(([label, value, sub]) =>
    `<div class="kpi-card"><small>${{label}}</small><strong>${{value}}</strong><span>${{sub}}</span></div>`
  ).join('');

  const categoryStats = summarizeByField(filtered, categories, 'category')
    .sort((a, b) => b.sales - a.sales || a.key.localeCompare(b.key));
  const ageStats = summarizeByField(filtered, ageGroups, 'ageGroup')
    .sort((a, b) => b.sales - a.sales || a.key.localeCompare(b.key));

  renderInsights(categoryStats, txCount, totalSales);
  renderHorizontalBars('category-chart', categoryStats, filters.category, 'category', '');
  renderHorizontalBars('age-chart', ageStats, filters.ageGroup, 'ageGroup', 'orange');
  renderShareComparison(categoryStats, txCount, totalSales);

  const monthStats = summarizeByField(filtered, months, 'month');
  const maxMonthSales = Math.max(...monthStats.map(item => item.sales), 1);
  const monthContainer = document.getElementById('month-chart');
  monthContainer.innerHTML = monthStats.map(item => {{
    const barHeight = (100 * item.sales / maxMonthSales).toFixed(2);
    const activeClass = filters.month === item.key ? 'month-col active' : 'month-col';
    return `<div class="${{activeClass}}" data-value="${{escapeHtml(item.key)}}" title="${{escapeHtml(item.key)}}: ${{formatAmount(item.sales, true)}} (${{item.tx}} tx)">
      <span class="month-val">${{formatShort(item.sales)}}</span>
      <div class="month-track"><div class="month-bar" style="height:${{barHeight}}%"></div></div>
      <span class="month-lbl">${{escapeHtml(item.key.slice(2))}}</span>
    </div>`;
  }}).join('');

  monthContainer.querySelectorAll('.month-col').forEach(colEl => {{
    colEl.addEventListener('click', () => toggleFilter('month', colEl.dataset.value));
  }});

  const breakdownRows = [];
  categories.forEach(cat => {{
    genders.forEach(gen => {{
      const matching = filtered.filter(row => row.category === cat && row.gender === gen);
      const sales = matching.reduce((sum, row) => sum + row.totalAmount, 0);
      breakdownRows.push({{ cat, gen, tx: matching.length, sales }});
    }});
  }});
  document.getElementById('category-gender-body').innerHTML = breakdownRows.map(item =>
    `<tr><td>${{escapeHtml(item.cat)}}</td><td>${{escapeHtml(item.gen)}}</td><td>${{formatInt(item.tx)}}</td><td>${{formatAmount(item.sales, true)}}</td></tr>`
  ).join('');
}}

const controlMap = [
  ['filter-category', 'category'],
  ['filter-gender', 'gender'],
  ['filter-age', 'ageGroup'],
  ['filter-month', 'month'],
  ['filter-tier', 'sizeTier']
];
controlMap.forEach(([elementId, key]) => {{
  document.getElementById(elementId).addEventListener('change', event => {{
    filters[key] = event.target.value;
    updateDashboard();
  }});
}});

document.getElementById('reset-filters').addEventListener('click', () => {{
  Object.keys(filters).forEach(key => {{ filters[key] = ''; }});
  syncDropdowns();
  updateDashboard();
}});

updateDashboard();
</script>
</body>
</html>'''
    output_path.write_text(html_content, encoding='utf-8')


def build_summary_svg(output_path, reports):
    """Generate a simple Vintage Blue & Orange SVG preview from SQLite results."""
    esc = html.escape
    coverage = reports[0][3][0]
    kpi = reports[4][3][0]
    category_rows = reports[5][3]
    month_rows = reports[6][3]

    font = 'Arial, Helvetica, sans-serif'
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="860" height="460" viewBox="0 0 860 460">',
        '<rect width="860" height="460" fill="#F8F7F4"/>',
        '<rect x="16" y="16" width="828" height="54" fill="#365B78"/>',
        f'<text x="28" y="40" font-family="{font}" font-size="18" font-weight="700" fill="#FFFFFF">Retail Sales &amp; Revenue Analytics</text>',
        f'<text x="28" y="58" font-family="{font}" font-size="12" fill="#F8F7F4">SQLite Summary | {esc(str(coverage[1]))} to {esc(str(coverage[2]))} | 13 SQL Queries Passed</text>',
    ]

    kpi_cards = [
        ('Transactions', f'{kpi[0]:,}'),
        ('Customers', f'{kpi[1]:,}'),
        ('Units Sold', f'{kpi[2]:,}'),
        ('Total Sales', f'{kpi[3]:,.0f}'),
        ('Avg Order', f'{kpi[4]:,.2f}'),
    ]
    for i, (label, value) in enumerate(kpi_cards):
        x = 16 + i * 168
        svg.append(f'<rect x="{x}" y="84" width="156" height="62" fill="#FFFFFF" stroke="#859A9B"/>')
        svg.append(f'<text x="{x + 12}" y="106" font-family="{font}" font-size="11" font-weight="700" fill="#365B78">{esc(label)}</text>')
        svg.append(f'<text x="{x + 12}" y="133" font-family="{font}" font-size="20" font-weight="700" fill="#30343B">{esc(value)}</text>')

    # Sales by category panel
    svg.append('<rect x="16" y="160" width="828" height="128" fill="#FFFFFF" stroke="#859A9B"/>')
    svg.append(f'<text x="28" y="184" font-family="{font}" font-size="14" font-weight="700" fill="#365B78">Sales by Product Category</text>')
    max_cat = max((r[3] for r in category_rows), default=1) or 1
    for idx, (cat_name, tx_count, _units, cat_sales) in enumerate(category_rows):
        ry = 198 + idx * 28
        bar_w = max(4.0, 520.0 * (cat_sales / max_cat))
        svg.append(f'<text x="28" y="{ry + 13}" font-family="{font}" font-size="12" font-weight="700" fill="#30343B">{esc(str(cat_name))}</text>')
        svg.append(f'<rect x="125" y="{ry}" width="520" height="16" fill="#E7E5DF" stroke="#859A9B"/>')
        svg.append(f'<rect x="125" y="{ry}" width="{bar_w:.1f}" height="16" fill="#365B78"/>')
        svg.append(f'<text x="830" y="{ry + 13}" text-anchor="end" font-family="{font}" font-size="12" fill="#30343B">{cat_sales:,.0f} ({tx_count} orders)</text>')

    # Monthly sales panel
    svg.append('<rect x="16" y="302" width="828" height="142" fill="#FFFFFF" stroke="#859A9B"/>')
    svg.append(f'<text x="28" y="326" font-family="{font}" font-size="14" font-weight="700" fill="#365B78">Monthly Sales Trend</text>')
    max_month = max((m[2] for m in month_rows), default=1) or 1
    step = 796 / max(len(month_rows), 1)
    bar_w = min(38.0, step * 0.62)
    base_y = 414
    for idx, (month_lbl, _tx, month_sales) in enumerate(month_rows):
        bh = max(3.0, 64.0 * (month_sales / max_month))
        bx = 32 + idx * step + (step - bar_w) / 2
        by = base_y - bh
        color = '#D18B47' if month_sales == max_month else '#365B78'
        svg.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bar_w:.1f}" height="{bh:.1f}" fill="{color}"/>')
        svg.append(f'<text x="{bx + bar_w / 2:.1f}" y="{by - 4:.1f}" text-anchor="middle" font-family="{font}" font-size="10" fill="#30343B">{month_sales / 1000:.1f}k</text>')
        svg.append(f'<text x="{bx + bar_w / 2:.1f}" y="{base_y + 15}" text-anchor="middle" font-family="{font}" font-size="11" fill="#30343B">{esc(month_lbl[2:])}</text>')

    svg.append('</svg>')
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text('\n'.join(svg), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sample', action='store_true', help='Run on the 13-row sample CSV instead of the full dataset.')
    parser.add_argument('--csv', type=Path, help='Run on a custom CSV path (optional).')
    args = parser.parse_args()
    if args.sample and args.csv:
        parser.error('Choose --sample or --csv, not both.')

    csv_path = ROOT / 'data' / 'sample_retail_sales.csv' if args.sample else (args.csv or ROOT / 'data' / 'retail_sales_dataset.csv')
    if not csv_path.is_file():
        parser.error(f'File not found: {csv_path}')

    source_rows = load_csv_rows(csv_path)
    mode_label = f'SAMPLE ONLY ({len(source_rows)} rows)' if args.sample else f'Full Dataset ({len(source_rows)} rows)'
    output_dir = ROOT / 'output'
    output_dir.mkdir(exist_ok=True)

    db = sqlite3.connect(':memory:')
    try:
        db.executescript((ROOT / '01_schema.sql').read_text(encoding='utf-8'))
        db.executemany('INSERT INTO retail_sales VALUES (?,?,?,?,?,?,?,?,?)', source_rows)

        reports = run_sql_files(db, ['02_quality_checks.sql', '03_sales_analysis.sql'], output_dir)
        verify_results(reports, source_rows)

        clean_rows = db.execute('SELECT * FROM retail_sales ORDER BY transaction_id').fetchall()
        save_csv(output_dir / 'retail_sales_clean.csv', DB_COLUMNS, clean_rows)

        dashboard_records = fetch_dashboard_records(db)
        build_dashboard_html(output_dir / 'dashboard.html', reports, mode_label, dashboard_records)

        if not args.sample and not args.csv:
            build_summary_svg(ROOT / 'assets' / 'dashboard_summary.svg', reports)

        print(f'Quality checks and aggregate reconciliation: PASS\n{mode_label}\nDashboard: {output_dir / "dashboard.html"}')
    finally:
        db.close()


if __name__ == '__main__':
    main()
