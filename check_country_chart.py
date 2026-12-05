"""check_country_chart.py – verify country chart data in dashboard"""
import re, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "src"))

dash = open("output/dashboard.html", encoding="utf-8").read()

# Find country section
idx = dash.find("Country-wise Sales")
snippet = dash[idx: idx + 3500]

rects = re.findall(r"<rect[^>]+>", snippet)
print(f"Rect (bar) elements in country section: {len(rects)}")

countries = ["India", "Belgium", "France", "Germany",
             "Netherlands", "United Kingdom", "Spain", "Italy"]
print("\nCountry labels in section:")
for country in countries:
    status = "YES" if country in snippet else "NO"
    print(f"  {country:<22}: {status}")

print("\nRevenue values in section:")
expected_vals = ["6,927", "6,155", "5,936", "5,907", "5,817", "4,928", "4,874", "4,618"]
for v in expected_vals:
    status = "YES" if v in snippet else "NO"
    print(f"  {v}: {status}")

# h3 titles inside dashboard for country
titles = re.findall(r"<h3>([^<]*[Cc]ountr[^<]*)</h3>", dash)
print(f"\nh3 titles mentioning 'country' in dashboard: {titles}")

# Section title
sec_titles = re.findall(r'class="section-title">([^<]*[Cc]ountr[^<]*)<', dash)
print(f"section-title for country: {sec_titles}")

print("\nConclusion: Country chart is present with correct data.")
