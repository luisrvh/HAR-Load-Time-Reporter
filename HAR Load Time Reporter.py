import json
import os
import tkinter as tk
from tkinter import filedialog, messagebox
import platform
import subprocess

THRESHOLD_SLOW = 1000
THRESHOLD_VERY_SLOW = 3000

TEMPLATE_HTML = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8" />
    <title>HAR Speed Dashboard - {filename}</title>
    <link rel="stylesheet" href="https://cdn.datatables.net/1.13.6/css/jquery.dataTables.min.css" />
    <script src="https://code.jquery.com/jquery-3.7.0.min.js"></script>
    <script src="https://cdn.datatables.net/1.13.6/js/jquery.dataTables.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body {{
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            background: linear-gradient(135deg, #f0f4f8, #d9e2ec);
            margin: 0; padding: 0;
            color: #1f2937;
        }}
        header {{
            background-color: #2563eb;
            color: white;
            padding: 25px 20px;
            text-align: center;
            box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4);
        }}
        header h1 {{
            margin: 0;
            font-weight: 700;
            font-size: 2rem;
            letter-spacing: 1px;
            text-shadow: 0 1px 3px rgba(0,0,0,0.3);
        }}
        header p {{
            margin-top: 6px;
            font-size: 1rem;
            opacity: 0.85;
        }}
        .container {{
            max-width: 1000px;
            margin: 30px auto 60px;
            background: white;
            border-radius: 14px;
            box-shadow: 0 8px 30px rgba(31, 41, 55, 0.12);
            padding: 25px 30px 40px;
        }}
        .kpis {{
            display: flex;
            justify-content: space-around;
            flex-wrap: wrap;
            gap: 20px;
            margin-bottom: 35px;
        }}
        .kpi {{
            background: #eff6ff;
            border-radius: 14px;
            flex: 1 1 18%;
            padding: 30px 25px;
            text-align: center;
            box-shadow: 0 4px 15px rgba(37, 99, 235, 0.15);
            transition: background-color 0.3s ease;
            cursor: default;
        }}
        .kpi:hover {{
            background: #dbeafe;
        }}
        .kpi h2 {{
            font-size: 3.2rem;
            color: #2563eb;
            margin: 0 0 10px;
            font-weight: 800;
        }}
        .kpi p {{
            font-size: 1.1rem;
            color: #4b5563;
            font-weight: 600;
        }}
        .chart-block {{
            max-width: 450px;
            margin: 0 auto 45px;
            text-align: center;
        }}
        .chart-block h3 {{
            font-weight: 700;
            font-size: 1.4rem;
            margin-bottom: 18px;
            color: #334155;
            text-shadow: 0 1px 1px rgba(0,0,0,0.05);
        }}
        #pieChart {{
            max-width: 100%;
            height: auto !important;
            cursor: pointer;
        }}
        .data-table {{
            margin-top: 10px;
        }}
        table.dataTable {{
            width: 100% !important;
            border-collapse: separate !important;
            border-spacing: 0 10px !important;
        }}
        table.dataTable thead th {{
            background: #2563eb;
            color: white;
            font-weight: 700;
            border: none !important;
            padding: 12px 18px !important;
            border-radius: 12px 12px 0 0;
            box-shadow: inset 0 -2px 4px rgba(0,0,0,0.15);
        }}
        table.dataTable tbody tr {{
            background: #f9fafb;
            border-radius: 10px;
            box-shadow: 0 2px 6px rgba(37, 99, 235, 0.08);
            transition: box-shadow 0.3s ease;
        }}
        table.dataTable tbody tr:hover {{
            box-shadow: 0 8px 20px rgba(37, 99, 235, 0.25);
        }}
        table.dataTable tbody tr td {{
            padding: 12px 18px !important;
            vertical-align: middle;
            color: #1f2937;
            font-weight: 500;
            border: none !important;
        }}
        /* Row colors by category */
        .normal {{
            background-color: #d1fae5 !important; /* verde suave */
        }}
        .slow {{
            background-color: #fef3c7 !important; /* amarillo suave */
        }}
        .very-slow {{
            background-color: #fee2e2 !important; /* rojo suave */
        }}
        /* Scroll smooth */
        html {{
            scroll-behavior: smooth;
        }}
        /* Responsive */
        @media (max-width: 600px) {{
            .kpis {{
                flex-direction: column;
                gap: 15px;
            }}
            .kpi {{
                flex: 1 1 100%;
            }}
            .container {{
                margin: 20px 10px 40px;
                padding: 20px;
            }}
        }}
    </style>
</head>
<body>
    <header>
        <h1>HAR Speed Dashboard: {filename}</h1>
        <p>Thresholds: Slow &gt; {threshold_slow:.3f} s, Very Slow &gt; {threshold_very_slow:.3f} s</p>
    </header>

    <div class="container">
        <div class="kpis">
            <div class="kpi">
                <h2>{total_requests}</h2>
                <p>Total Requests</p>
            </div>
            <div class="kpi">
                <h2>{avg_time:.3f} s</h2>
                <p>Average Time</p>
            </div>
            <div class="kpi">
                <h2>{count_slow}</h2>
                <p>Slow Requests (&gt; {threshold_slow:.3f} s)</p>
            </div>
            <div class="kpi">
                <h2>{count_very_slow}</h2>
                <p>Very Slow Requests (&gt; {threshold_very_slow:.3f} s)</p>
            </div>
        </div>

        <div class="chart-block">
            <h3>Request Categories Distribution</h3>
            <canvas id="pieChart" height="250"></canvas>
        </div>

        <div class="data-table" id="dataTableSection">
            <h3>Request Details</h3>
            <table id="harTable" class="display" style="width:100%">
                <thead>
                    <tr>
                        <th>#</th>
                        <th>Method</th>
                        <th>URL</th>
                        <th>Status</th>
                        <th>Time (s)</th>
                        <th>Date/Time</th>
                        <th>Category</th>
                    </tr>
                </thead>
                <tbody>
                    {rows}
                </tbody>
            </table>
        </div>
    </div>

<script>
    $(document).ready(function() {{
        // Initialize DataTable with column search for category filtering
        var table = $('#harTable').DataTable({{
            pageLength: 25,
            order: [[0, 'asc']],
            responsive: true,
            columnDefs: [
                {{ targets: 6, visible: false }}  // Hide category column by default
            ]
        }});

        const pieChart = new Chart(document.getElementById('pieChart'), {{
            type: 'pie',
            data: {{
                labels: ['Normal Requests (≤ {threshold_slow:.3f} s)', 'Slow Requests (> {threshold_slow:.3f} s)', 'Very Slow Requests (> {threshold_very_slow:.3f} s)'],
                datasets: [{{
                    label: 'Request Distribution',
                    data: [{count_normal}, {count_slow}, {count_very_slow}],
                    backgroundColor: [
                        'rgba(34, 197, 94, 0.8)',   // verde
                        'rgba(250, 204, 21, 0.8)',   // amarillo
                        'rgba(239, 68, 68, 0.8)'     // rojo
                    ],
                    borderColor: [
                        'rgba(22, 163, 74, 1)',
                        'rgba(202, 138, 4, 1)',
                        'rgba(220, 38, 38, 1)'
                    ],
                    borderWidth: 1
                }}]
            }},
            options: {{
                responsive: true,
                plugins: {{
                    legend: {{
                        position: 'bottom',
                        labels: {{
                            font: {{ size: 14, weight: '600' }},
                            color: '#1f2937',
                            padding: 20,
                            boxWidth: 18,
                        }},
                    }},
                    tooltip: {{
                        callbacks: {{
                            label: ctx => ctx.label + ': ' + ctx.parsed + ' (' + (ctx.parsed / {total_requests} * 100).toFixed(2) + '%)'
                        }}
                    }}
                }},
                onClick: (evt, activeEls) => {{
                    if (activeEls.length > 0) {{
                        const idx = activeEls[0].index;
                        const categories = ['normal', 'slow', 'very-slow'];
                        const selectedCategory = categories[idx];

                        // Scroll to table section
                        document.getElementById('dataTableSection').scrollIntoView({{behavior: 'smooth'}});

                        // Clear previous filter
                        table.search('').columns().search('').draw();

                        // Filter by category (in hidden column 6)
                        table.column(6).search(selectedCategory).draw();
                    }}
                }}
            }}
        }});
    }});
</script>
</body>
</html>
"""


def classify_time(t):
    if t > THRESHOLD_VERY_SLOW:
        return "very-slow"
    elif t > THRESHOLD_SLOW:
        return "slow"
    else:
        return "normal"


def generate_row(index, entry):
    request = entry['request']
    response = entry['response']
    time = entry.get('time', 0)
    startedDateTime = entry.get('startedDateTime', '')
    method = request.get('method', '')
    url = request.get('url', '')
    status = response.get('status', '')

    short_url = url if len(url) <= 60 else url[:60] + "..."
    category = classify_time(time)
    return f"""
    <tr class="{category}">
        <td>{index}</td>
        <td>{method}</td>
        <td title="{url}">{short_url}</td>
        <td>{status}</td>
        <td>{round(time / 1000, 3)}</td>
        <td>{startedDateTime}</td>
        <td>{category}</td>
    </tr>
    """


def har_to_html(har_path):
    with open(har_path, 'r', encoding='utf-8') as f:
        har_data = json.load(f)

    entries = har_data['log']['entries']
    rows = ""
    total_time = 0
    count_slow = 0
    count_very_slow = 0
    count_normal = 0

    for i, entry in enumerate(entries):
        time_ms = entry.get('time', 0)
        total_time += time_ms

        category = classify_time(time_ms)
        if category == "very-slow":
            count_very_slow += 1
        elif category == "slow":
            count_slow += 1
        else:
            count_normal += 1

        rows += generate_row(i + 1, entry)

    avg_time = total_time / len(entries) / 1000 if entries else 0

    html = TEMPLATE_HTML.format(
        filename=os.path.basename(har_path),
        rows=rows,
        threshold_slow=THRESHOLD_SLOW / 1000,
        threshold_very_slow=THRESHOLD_VERY_SLOW / 1000,
        total_requests=len(entries),
        avg_time=avg_time,
        count_slow=count_slow,
        count_very_slow=count_very_slow,
        count_normal=count_normal,
    )

    out_path = os.path.splitext(har_path)[0] + "_speed.html"
    with open(out_path, 'w', encoding='utf-8') as f:
        f.write(html)

    return out_path


def open_in_browser(path):
    if platform.system() == "Windows":
        os.startfile(path)
    elif platform.system() == "Darwin":
        subprocess.run(["open", path])
    else:
        subprocess.run(["xdg-open", path])


def main():
    root = tk.Tk()
    root.withdraw()
    har_path = filedialog.askopenfilename(
        title="Select HAR file",
        filetypes=[("HAR files", "*.har"), ("All files", "*.*")]
    )
    if not har_path:
        messagebox.showinfo("Info", "No HAR file selected, exiting.")
        return

    try:
        out_html = har_to_html(har_path)
        messagebox.showinfo("Success", f"Report generated:\n{out_html}")
        open_in_browser(out_html)
    except Exception as e:
        messagebox.showerror("Error", f"Failed to process HAR:\n{e}")


if __name__ == "__main__":
    main()
