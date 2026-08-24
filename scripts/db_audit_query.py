import sqlite3

conn = sqlite3.connect('data/netsage.db')
conn.row_factory = sqlite3.Row
c = conn.cursor()

c.execute("SELECT case_id, review_status, reviewer_name, verification_status FROM reviews WHERE is_seed=0 AND review_status IN ('EDITED','REJECTED') ORDER BY case_id")
rows = c.fetchall()
print("GENUINE EDITED/REJECTED (human-corrected AI diagnoses):")
for r in rows:
    print("  ", dict(r))

c.execute("SELECT COUNT(case_id) FROM (SELECT DISTINCT case_id FROM reviews WHERE is_seed=0 AND review_status IN ('EDITED','REJECTED'))")
row = c.fetchone()
print("Distinct corrected cases:", row[0])

c.execute("SELECT COUNT(case_id) FROM (SELECT DISTINCT case_id FROM reviews WHERE is_seed=0 AND review_status='ACCEPTED')")
row = c.fetchone()
print("Distinct ACCEPTED cases:", row[0])

c.execute("SELECT COUNT(case_id) FROM (SELECT DISTINCT case_id FROM reviews WHERE verification_status='LAB_VERIFIED')")
row = c.fetchone()
print("Distinct LAB_VERIFIED cases:", row[0])

# Check which case_ids have ANY review
c.execute("SELECT DISTINCT case_id FROM reviews WHERE is_seed=0 ORDER BY case_id")
print("\nAll genuinely reviewed case_ids:")
for r in c.fetchall():
    print(" ", r["case_id"])

conn.close()
