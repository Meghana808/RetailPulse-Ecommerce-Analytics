import urllib.request, json

base = 'http://localhost:5001'

# 1. Frontend HTML contains correct sections
r = urllib.request.urlopen(base+'/')
html = r.read().decode('utf-8')
checks = ['Home Dashboard','Executive Summary','Dataset Overview','Sales Analysis',
          'Product Analysis','Category Sales','Monthly Sales','City-wise Sales',
          'Customer Analysis','Payment Methods','Order Analysis','Key Findings','Recommendations']
for c in checks:
    assert c in html, 'Missing section: '+c
print('PASS: All 13 navigation sections present in frontend')

# 2. Chart.js loaded
assert 'chart.js' in html.lower() or 'Chart' in html
print('PASS: Chart.js included')

# 3. API fetch calls present
assert 'apiFetch' in html
print('PASS: Fetch API calls present')

# 4. Loading messages present
assert 'Loading' in html
print('PASS: Loading messages present')

# 5. Error messages present
assert 'Backend not reachable' in html or 'API Offline' in html
print('PASS: Error/offline messages present')

# 6. Verify actual numbers from dataset
r2 = urllib.request.urlopen(base+'/api/dashboard')
d = json.loads(r2.read())
assert d['total_sales'] == 45165.85, 'sales mismatch'
assert d['total_orders'] == 251, 'orders mismatch'
assert d['total_customers'] == 119, 'customers mismatch'
print('PASS: All KPIs match actual CSV data')
print('  Sales: GBP '+str(d['total_sales']))
print('  Orders: '+str(d['total_orders']))
print('  Customers: '+str(d['total_customers']))
print('  AOV: GBP '+str(d['avg_order_value']))

# 7. Report generated
import os
report = r'C:\Users\hp\OneDrive\文档\RetailPulse\output\report_summary.html'
assert os.path.exists(report) and os.path.getsize(report) > 5000, 'report not found'
print('PASS: report_summary.html exists ('+str(os.path.getsize(report))+' bytes)')

print()
print('=== ALL INTEGRATION TESTS PASSED ===')
