import sqlite3

DB_FILE = "leads.db"

conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()

# Tạo bảng
cursor.execute("""
CREATE TABLE IF NOT EXISTS properties (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL,
    property_type TEXT NOT NULL,
    location TEXT NOT NULL,
    price_million REAL NOT NULL,
    status TEXT NOT NULL DEFAULT 'available',
    description TEXT,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
)
""")

# Kiểm tra đã có data chưa
cursor.execute("SELECT COUNT(*) FROM properties")
if cursor.fetchone()[0] == 0:
    cursor.executemany("""
        INSERT INTO properties (title, property_type, location, price_million, status, description) 
        VALUES (?, ?, ?, ?, ?, ?)
    """, [
        ('Phòng trọ gác lửng gần chợ Hạnh Thông Tây', 'room', 'Gò Vấp', 2.8, 'available', 'Gần chợ, giờ giấc tự do'),
        ('Studio mini full nội thất', 'studio', 'Tân Bình', 3.0, 'available', 'Có máy lạnh, chỗ để xe'),
        ('Phòng trọ có ban công thoáng', 'room', 'Phú Nhuận', 3.2, 'available', 'Khu yên tĩnh, gần công viên'),
    ])
    print("✅ Đã seed 3 phòng mẫu")
else:
    print("✅ Bảng properties đã có data")

conn.commit()
conn.close()

# Verify
conn = sqlite3.connect(DB_FILE)
cursor = conn.cursor()
cursor.execute("SELECT * FROM properties LIMIT 3")
print("Dữ liệu đã seed:")
for row in cursor.fetchall():
    print(row)
conn.close()