# Benchmark Queries & Gold Answers — EV/VinFast Domain

**Prepared for:** Exercise 3.2 — Retrieval Evaluation  
**Domain:** Electric Vehicle (EV) Policies  
**Total Queries:** 5  

---

## Query 1: Giá mua pin VF8 Eco/Plus năm 2025

**Query Text:**
```
Giá mua pin VF8 Eco/Plus năm 2025 là bao nhiêu?
```

**Gold Answer:**
```
Pin SDI: 128.250.000 VNĐ
Pin CATL: 135.000.000 VNĐ
```

**Source Document:** `battery_0326.md`  
**Section:** "Nội dung Chính sách" → Bảng giá  
**Metadata Needed:** `category: battery, date: 2026-03`

---

## Query 2: Khách hàng mua xe từ ngày nào được ưu đãi sạc pin miễn phí?

**Query Text:**
```
Khách hàng mua VF 5 từ ngày nào được ưu đãi sạc pin miễn phí?
```

**Gold Answer:**
```
Khách hàng mua xe từ ngày 10/02/2026 trở lên được ưu đãi miễn phí 10 lần sạc đầu tiên/xe/tháng 
tại trụ sạc V-Green cho đến hết ngày 10/02/2029.
```

**Source Document:** `charging_ev_0326.md`  
**Section:** "Đối tượng áp dụng: Các xe mua từ ngày 10/02/2026"  
**Metadata Needed:** `category: charging, date: 2026-03`

---

## Query 3: VinFast có khuyến mại nào cho khách hàng đặt cọc trong tháng 3/2026?

**Query Text:**
```
VinFast dành ưu đãi gì cho khách hàng đặt cọc mua VF 9 trong giai đoạn 20-22/03/2026?
```

**Gold Answer:**
```
Khách hàng được tặng Voucher trị giá 20.000.000 VNĐ 
(điều kiện: phải xuất hóa đơn trước hết ngày 30/06/2026)
```

**Source Document:** `sales_0326.md`  
**Section:** "Chương trình tặng Voucher chương trình Giờ Trái Đất"  
**Metadata Needed:** `category: sales, date: 2026-03`

---

## Query 4: Hỗ trợ chuyển đổi pin thuê sang mua còn áp dụng đến khi nào? 🔴 *[METADATA REQUIRED]*

**Query Text:**
```
Chương trình hỗ trợ khách hàng chuyển đổi pin thuê sang pin mua còn áp dụng đến ngày nào?
```

**Gold Answer:**
```
Đến hết ngày 30/4/2026. Sau ngày 30/4/2026 VinFast sẽ dừng chương trình chuyển đổi từ pin thuê 
sang pin mua.
```

**Source Document:** `battery_0326.md`  
**Section:** "Thời gian áp dụng"  
**Metadata Filter:** `category: battery` — (Để phân biệt với queries về sạc/sales)  
**Why Metadata Matters:** Nếu không filter, retriever có thể trả về thông tin về sạc hay sales thay vì pin

---

## Query 5: EC Van được ưu đãi sạc pin bao nhiêu lần/tháng?

**Query Text:**
```
EC Van được ưu đãi sạc pin miễn phí bao nhiêu lần mỗi tháng?
```

**Gold Answer:**
```
EC Van được ưu đãi miễn phí 20 lần sạc đầu tiên/xe/tháng 
tại trụ sạc V-Green cho đến hết 10/02/2029.
```

**Source Document:** `charging_ev_0326.md`  
**Section:** "Ưu đãi" → EC Van và Minio Green  
**Metadata Needed:** `category: charging, date: 2026-03`

---

## 📊 Summary Table

| #   | Query                                  | Domain                    | Metadata                | Difficulty                 |
| --- | -------------------------------------- | ------------------------- | ----------------------- | -------------------------- |
| 1   | Giá pin VF8 năm 2025?                  | Battery/Pricing           | `category: battery`     | Easy (table lookup)        |
| 2   | Khách hàng mua từ khi được ưu đãi sạc? | Charging/Policy           | `category: charging`    | Medium (specific date)     |
| 3   | Voucher cho VF 9 tháng 3?              | Sales/Promo               | `category: sales`       | Medium (date range)        |
| 4   | **Hạn áp dụng chuyển đổi pin?**        | **Battery/Policy**        | **`category: battery`** | **Hard (requires filter)** |
| 5   | EC Van sạc bao nhiêu lần?              | Charging/Product-specific | `category: charging`    | Easy                       |

---

## 🎯 Mục đích Benchmark

- **Query 1, 5:** Dễ (direct lookup)
- **Query 2, 3:** Trung bình (specific conditions)
- **Query 4:** Khó (metadata filtering bắt buộc)

Mục tiêu: Test xem strategy nào retrieve chính xác nhất, especially Query 4 với metadata filter.

---

## 📝 Cách sử dụng

1. Mỗi thành viên chạy 5 queries với strategy riêng
2. Ghi **top-3 kết quả** cho mỗi query
3. So sánh: Cách nào tìm được chunk đúng?
4. Đặc biệt lưu ý Query 4: Có metadata filter giúp hay không?

---

**Prepared:** 2026-04-10  
**For:** Day 7 Lab — EV/VinFast Dataset
