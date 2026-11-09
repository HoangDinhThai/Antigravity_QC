---
name: backlog-task-analyzer
description: >-
  Đọc task từ link/key Backlog, phân tích và giải thích yêu cầu nghiệp vụ một cách chi tiết,
  dễ hiểu, sau đó tự động sinh bộ manual test cases đầy đủ các trường hợp (Happy path, Negative,
  Boundary, Edge cases, UI/UX, Authorization) theo chuẩn bảng Markdown. Kích hoạt khi người dùng
  dán link Backlog (e.g., https://xxx.backlog.com/view/PROJ-123), nhắc tới issue key (e.g. PROJ-123),
  hoặc yêu cầu "đọc task backlog", "phân tích task backlog", "lên testcase từ link backlog",
  "đọc link backlog phân tích và tạo testcase".
---

# Backlog Task Analyzer & Test Case Generator

Skill này chịu trách nhiệm tự động lấy thông tin chi tiết một task/issue từ Backlog qua link URL hoặc Issue Key, thực hiện phân tích và giải thích nghiệp vụ một cách cực kỳ chi tiết, dễ hiểu, sau đó xây dựng bộ Manual Test Cases bao phủ toàn bộ các kịch bản (Positive, Negative, Boundary, Edge cases, UI/UX, Security/Permission).

---

## 🎯 Khi Nào Kích Hoạt (Triggers)

Tự động kích hoạt khi người dùng:
- Dán URL Backlog (Ví dụ: `https://<space>.backlog.com/view/PROJ-123` hoặc `https://<space>.backlog.jp/view/PROJ-123`).
- Nhắc tới Issue Key kết hợp yêu cầu đọc/lên testcase (Ví dụ: "Đọc giúp mình task SDR-456", "Phân tích task ADF-789 và lên testcase").
- Sử dụng các câu lệnh: `phân tích task backlog`, `đọc link backlog`, `lên testcase từ backlog`, `tạo test case cho task này`.

---

## 🛠️ Quy Trình Thực Hiện (Workflow 4 Bước)

### Bước 1: Trích Xuất & Truy Vấn Thông Tin Từ Backlog

1. **Parse Input**:
   - Trích xuất `issueKey` từ URL hoặc văn bản người dùng gửi (Ví dụ: từ `https://sdr.backlog.com/view/SDR-205` lấy ra `SDR-205`).
2. **Gửi API Lấy Thông Tin (MCP Backlog Tools)**:
   - Lấy thông tin Task chính: Gọi `mcp_backlog_get_issue(issueKey="SDR-205")`. Thu thập `summary`, `description`, `issueType`, `priority`, `status`, `assignee`, `customFields`.
   - Lấy thảo luận bổ sung: Gọi `mcp_backlog_get_issue_comments(issueKey="SDR-205")` để nắm các yêu cầu làm rõ, trao đổi giữa Dev, BA, QC.
   - Nếu task có file đính kèm/spec: Gọi `mcp_backlog_get_issue_attachments(issueKey="SDR-205")` để kiểm tra.

---

### Bước 2: Phân Tích & Xuất File Tài Liệu (Analysis Artifact File - BẮT BUỘC)

> [!IMPORTANT]
> **NGUYÊN TẮC BẮT BUỘC:** Tuyệt đối **KHÔNG xả tài liệu phân tích dài lê thê vào khung chat**. Bắt buộc dùng tool `write_file` để tạo file Markdown Artifact `analysis_<issueKey>.md` trong thư mục Artifact (`<appDataDir>/brain/<conversation-id>/analysis_<issueKey>.md` với `ArtifactMetadata: { UserFacing: true, RequestFeedback: false }`) để Antigravity mở tab xem trực quan. Khung chat chỉ tóm tắt ngắn 2–3 câu và dẫn link đến file Artifact.

**Cấu trúc chuẩn của File `analysis_<issueKey>.md`:**
1. **Tiêu đề chính**: `# Phân tích task {Mã Task} - [{Module}] {Tên Task}`
2. **Bảng thuộc tính (Metadata Table)**:
   | Thuộc tính | Giá trị |
   |---|---|
   | Link | `https://<space>.backlog.com/view/{issueKey}` |
   | Loại / Ưu tiên | `{issueType} / {priority}` |
   | Trạng thái | `{status}` |
   | Người làm | `{assignee}` |
   | Milestone | `{milestone}` |
   | Task cha | `{parentIssue}` |
   | Merge Request | `{MR Link nếu có}` |
   | Đính kèm | `{file attachments}` |
3. **Hộp cảnh báo / Điểm lưu ý trọng yếu (Alert Box)**:
   - Dùng `> [!NOTE]`, `> [!IMPORTANT]`, `> [!WARNING]` nêu bật phạm vi ngầm (comment Dev/MR, commit), rủi ro, điểm khác biệt giữa tiêu đề task và thực tế triển khai.
4. **1. Tóm tắt mục tiêu (Executive Summary)**:
   - **Trước đây:** Hiện trạng cũ của hệ thống.
   - **Sau thay đổi:** Cơ chế và hành vi mới.
   - **Người dùng bị ảnh hưởng:** Các vai trò / đối tượng liên quan.
5. **2. Mô hình trạng thái / Luồng nghiệp vụ (Mermaid Diagram)**:
   - Bắt buộc vẽ sơ đồ bằng Mermaid (`stateDiagram-v2` hoặc `flowchart TD / LR`) mô tả trực quan các trạng thái và hành động tương ứng.
6. **3. Bảng quy tắc & Hành vi chi tiết (Rules / Behavior Matrix)**:
   - Bảng phân định trạng thái, nhãn trên UI, quyền hạn của từng vai trò (Ai được sửa? Nút nào enable/disable?).
7. **4. Quy tắc nghiệp vụ & Ràng buộc dữ liệu (Validation Rules & Constraints)**:
   - Điều kiện đầu vào, giới hạn ký tự, unique, format.
8. **5. Điểm cần lưu ý & Rủi ro tiềm ẩn (Edge Cases / Caveats)**.

---

### Bước 3: Xây Dựng Bộ Test Cases Bao Phủ Toàn Diện

Áp dụng kỹ thuật QA chuẩn (Equivalence Partitioning, Boundary Value Analysis, Decision Table, Error Guessing):

1. **Phân Nhóm Test Scenarios**:
   - 🟢 **Happy Path (Positive)**: Các kịch bản sử dụng chuẩn, dữ liệu nhập hợp lệ, thực thi thành công.
   - 🔴 **Negative & Validation**: Nhập thiếu trường bắt buộc, nhập sai định dạng, dữ liệu đã tồn tại, vượt giới hạn cho phép.
   - 🟡 **Boundary Value Analysis (BVA)**: Giá trị biên dưới, biên trên, sát biên (`min-1`, `min`, `max`, `max+1`).
   - 🟣 **Edge Cases & System Exceptions**: Chuỗi văn bản siêu dài, ký tự đặc biệt/HTML/Emoji, click đúp liên tục (double click), mất kết nối giữa chừng, timeout.
   - 🔵 **UI/UX & Ergonomics**: Căn chỉnh button, hiển thị tooltip, màu sắc thông báo lỗi, trạng thái disable nút submit khi form chưa đủ điều kiện.
   - 🟠 **Permission & Role Security (nếu có)**: Phân quyền theo vai trò (Admin, Manager, User), truy cập không hợp lệ qua URL.

2. **Quy Tắc Viết Test Case (BẮT BUỘC NGUYÊN TẮC)**:
   - **Quy chuẩn phân cấp tiêu đề 3 tầng (Feature ➔ Title_1 ➔ Title_2)**:
     * **Feature**: Khối tính năng lớn (ví dụ: `01. Bố cục & Hiển thị`, `02. Phân quyền & Điều kiện kích hoạt`, `03. Luồng nghiệp vụ chính`, `04. Field Validation`...).
     * **Test Case Title_1**: Tên nhóm con / Chủ đề kiểm thử cấp 1 (ví dụ: `Quyền truy cập`, `Phiên đăng nhập`, `Phân quyền trường Tên Sale`, `Tạo mới thông tin BĐS`). Các test case cùng chủ đề con này sẽ được gom nhóm để tự động gộp ô (Merge Cells).
     * **Test Case Title_2**: Tiêu đề kịch bản chi tiết, phản ánh rõ hành vi (ví dụ: `Tạo thành công với dữ liệu hợp lệ (Property Manager)`, `Bỏ trống` hoặc `Bỏ trống trường [物件名]`).
     * **CẤM TUYỆT ĐỐI lặp lại tiền tố:** Không lặp lại tiền tố của Title_1 trong Title_2 (❌ CẤM: `Quyền truy cập - Người dùng chỉ có quyền xem` ➔ ✅ ĐÚNG: Title_1: `Quyền truy cập`, Title_2: `Người dùng chỉ có quyền xem`).
     * **Quy tắc khi không có kịch bản con / Ca đơn lẻ (Single Case):** Nếu ca kiểm thử độc lập không có các nhánh con, chỉ điền tên vào `Test Case Title_1`, còn `Test Case Title_2` **bắt buộc để trống hoàn toàn (tuyệt đối KHÔNG dùng `""`, không điền chuỗi hai dấu ngoặc kép)**. CẤM copy lặp lại y hệt nội dung của Title_1 sang Title_2.
   - **Quy tắc đặt tên giá trị biên / độ dài (Cực kỳ ngắn gọn, đi thẳng vào số liệu):**
     * Đặt tên ngắn gọn, nêu rõ số lượng/kích thước giá trị thử nghiệm, không viết câu giải thích dài dòng kèm ngoặc đơn.
     * ❌ CẤM: `Nhập thiếu chữ số (9 số hoặc 11 số)` ➔ ✅ ĐÚNG: `Nhập 9 chữ số` (hoặc `Nhập 11 chữ số`)
     * ❌ CẤM: `Nhập vượt quá 12 chữ số (13 số)` ➔ ✅ ĐÚNG: `Nhập 13 chữ số`
     * ❌ CẤM: `Nhập quá ký tự tối đa (256 ký tự)` ➔ ✅ ĐÚNG: `Nhập 256 ký tự`
   - **Quy tắc đặt tên Ca kiểm thử Bỏ trống trường (CẤM GHI CHUNG CHUNG "TRƯỜNG BẮT BUỘC"):**
     * Tuyệt đối CẤM ghi thêm "trường bắt buộc" một cách chung chung như `Bỏ trống trường bắt buộc`, `Để trống trường bắt buộc`.
     * Bắt buộc chọn 1 trong 2 cách viết chuẩn:
       - **Cách 1 (Khuyến nghị - Cực kỳ ngắn gọn):** Chỉ ghi đúng: `Bỏ trống` (vì cột `Test Case Title_1` đã ghi rõ tên trường, ví dụ: Title_1: `Kiểm tra trường Tên khách hàng` ➔ Title_2: `Bỏ trống`).
       - **Cách 2:** Ghi đích danh tên trường: `Bỏ trống trường <Tên trường chính xác>` (sau chữ "Bỏ trống trường" là tên chính xác của trường đó, ví dụ: `Bỏ trống trường Tên khách hàng`).
     * ❌ CẤM: `Bỏ trống trường bắt buộc`, `Để trống trường bắt buộc`, `Không nhập trường bắt buộc`
     * ✅ ĐÚNG: `Bỏ trống` hoặc `Bỏ trống trường Tên khách hàng`
   - **Quy tắc giãn cách dòng trong Steps & Expected Result (BẮT BUỘC):**
     * Giữa các ý đánh số (`1. ...`, `2. ...`) hoặc gạch đầu dòng, **bắt buộc có 1 dòng trống** (`<br><br>` trong Markdown hoặc 2 dấu xuống dòng `\n\n` trên Google Sheet) để nhìn thoáng mắt, dễ theo dõi, tuyệt đối không viết dính sát một dòng.
   - **Tên Test Case**: Viết bằng **TIẾNG VIỆT CỰC KỲ NGẮN GỌN, RÕ RÀNG**, câu từ chuẩn hóa để BrSE/Comtor có thể đọc hiểu và dịch ngay sang tiếng Nhật một cách dễ dàng. Không cần dịch sẵn tiếng Nhật trong bảng (trừ các tên nút/UI element bằng tiếng Nhật giữ nguyên trong ngoặc vuông `[物件詳細]`).
   - **Test Data (BẮT BUỘC BÁM SÁT NGỮ CẢNH TASK & DOMAIN)**:
     * **Tuyệt đối KHÔNG thêm dấu nháy đơn `''` vào giá trị:** Chỉ ghi giá trị thuần túy (ví dụ: `SĐT: 0912345678`, CẤM ghi `SĐT: '0912345678'`) để người dùng dễ quan sát và copy trực tiếp vào hệ thống.
     * **Bắt buộc xuống dòng khi có nhiều trường dữ liệu:** Khi có nhiều dữ liệu test trong một kịch bản, **bắt buộc xuống dòng** (dùng `<br>` trong Markdown, `\n` trên Google Sheets) giữa các dòng dữ liệu để dễ dàng quan sát và copy từng trường.
     * ❌ **CẤM HOÀN TOÀN**: Dùng dữ liệu test kiểu chung chung, rập khuôn, ngây ngô (như `nhập email đúng`, `nhập pass sai`, `abc@gmail.com`, `admin@123`, `123456`, `test_data_1`).
     * ✅ **BẮT BUỘC BÁM SÁT NGỮ CẢNH TASK & DỰ ÁN**:
       - **Trích xuất trực tiếp từ Task Spec & Comments**: Thu thập toàn bộ các trường thông tin, mã entity, role, trạng thái, định dạng, giới hạn ký tự (min/max), regex xuất hiện trong mô tả task, bình luận của BA/Dev hoặc tài liệu đính kèm để làm Test Data.
       - **Bám sát Lĩnh vực Nghiệp vụ (Domain Context)**: Dùng danh từ, thuật ngữ, mẫu dữ liệu thực tế đúng lĩnh vực nghiệp vụ của dự án (ví dụ: với dự án Bất động sản Nhật Bản -> Mã BĐS `RE-2026-TK01`, Tên dự án `パークホームズ恵比寿`, Địa chỉ `東京都渋谷区恵比寿1-2-3`, Giá bán `65,000,000 JPY`, Diện tích `75.5m²`; với E-commerce -> Mã SKU `SKU-IP15-PRO-256`, Tên sản phẩm `iPhone 15 Pro 256GB Gold`...).
       - **Đúng Role & Account quy định**: Dùng đúng tên tài khoản, role/quyền hạn được đề cập trong task (ví dụ: `property_mgr_01@sdr.jp` với Role `[Property Manager]`, không dùng role `admin` chung chung nếu task yêu cầu role cụ thể).
       - **Data Negative / Boundary bám sát Rule Task**: Dữ liệu vi phạm phải phản ánh đúng điểm gãy nghiệp vụ được định nghĩa trong task. (Ví dụ: Task yêu cầu nhập Mã bưu điện Nhật 7 chữ số -> Negative Data: `100-0001` (chứa dấu gạch ngang), `100001` (thiếu số), `10000012` (thừa số)).
       - **Minh họa so sánh Data**:
         | Trường hợp | ❌ Data Chung Chung (CẤM) | ✅ Data Bám Sát Task & Ngữ Cảnh (BẮT BUỘC) |
         |---|---|---|
         | Form BĐS hợp lệ | `Tên: House 1`, `Giá: 1000`, `Địa chỉ: ABC` | `Tên: パークホームズ恵比寿`, `Giá: 65,000,000 JPY`, `Địa chỉ: 東京都渋谷区恵比寿1-2-3` |
         | Vượt giới hạn ký tự | `Tên dài: abcdefghijklmnopqrstuvwxyz...` | `Tên dài > 50 chars`: "Dự án căn hộ chung cư cao cấp Grand Maison Shinjuku Tower Block A (Phiên bản mở rộng 2026)" |
         | Tài khoản & Quyền | `User: admin`, `Role: user` | `Account: property_mgr_01@sdr.jp`, `Role: [Property Manager]` (đúng role trong task) |
   - **Test Steps (Chỉ ghi hành động thao tác, CẤM lặp lại dữ liệu)**:
     * Các bước nguyên tử (Atomic steps), rõ ràng (ví dụ: `1. Nhập SĐT.<br><br>2. Bấm [Cập nhật].`), giữa các bước dùng `<br><br>`.
     * **TUYỆT ĐỐI CẤM LẶP LẠI GIÁ TRỊ DỮ LIỆU CỤ THỂ VÀO BƯỚC TEST**: Không viết các giá trị cụ thể (như SĐT '0987654321', email, mã số...) hoặc các câu giải thích/ghi chú dữ liệu (như "giữ nguyên dữ liệu của CTV-001") vào Test Steps vì toàn bộ giá trị đã được quy định ở cột `Test Data`.
     * ❌ CẤM: `1. Nhập SĐT '0987654321'<br><br>2. CCCD và Email giữ nguyên của CTV-001<br><br>3. Bấm [Cập nhật]`
     * ✅ ĐÚNG: `1. Nhập SĐT.<br><br>2. Bấm [Cập nhật].` *(Cột Test Data ghi rõ: `SĐT: '0987654321', CCCD: '001203004567', Email: 'nguyenvanan@example.com'`)*
   - **Expected Result (Cực kỳ ngắn gọn, đúng trọng tâm)**:
     * Cụ thể, đo lường được, giữa các ý kết quả dùng `<br><br>` (hoặc `\n\n` trên Sheets). Tuyệt đối CẤM viết dài dòng lan man.
     * **Màn Tạo mới thành công**: Nội dung câu thông báo thành công và hành động đóng hộp thoại/chuyển màn list linh động theo đặc tả từng dự án. Bắt buộc nêu rõ bản ghi mới hiển thị ngay ngoài màn list, các thông tin tạo mới hiển thị đúng và đủ tại các cột tương ứng bên ngoài màn list (nếu có cột tương ứng).
       - *Ví dụ tham khảo:* `1. Hiển thị thông báo "Thêm mới thành công." và đóng hộp thoại.<br><br>2. Bản ghi mới hiển thị ngay trên danh sách với đầy đủ và chính xác các thông tin tại các cột tương ứng.`
     * **Màn Cập nhật thành công**: Nội dung câu thông báo thành công và đóng form linh động theo thực tế dự án. Bắt buộc nêu rõ giá trị mới hiển thị ngay tại màn chi tiết của bản ghi, hiển thị ngoài màn list, và khi mở lại bản ghi đó thì giá trị bên trong màn hình chỉnh sửa cũng hiển thị đúng giá trị mới.
       - *Ví dụ tham khảo:* `1. Hiển thị thông báo "Cập nhật thành công." và đóng hộp thoại.<br><br>2. Giá trị mới hiển thị ngay ngoài màn hình danh sách và màn chi tiết.<br><br>3. Khi mở lại bản ghi, các thông tin vừa chỉnh sửa hiển thị đúng giá trị mới.`

3. **Định Dạng Bảng Output (Markdown Table)**:

```markdown
| TC ID | Feature | Test Case Title_1 | Test Case Title_2 | Pre-Condition | Test Steps | Test Data | Expected Result | Priority |
|---|---|---|---|---|---|---|---|---|
| TC_01 | 01. Quản lý Bất Động Sản | Tạo mới thông tin BĐS | Tạo mới BĐS thành công với dữ liệu hợp lệ (Property Manager) | 1. Đã đăng nhập bằng tài khoản `property_mgr_01@sdr.jp`<br><br>2. Đã ở trang `/properties/create` | 1. Nhập Mã BĐS vào ô [物件コード]<br><br>2. Nhập Tên BĐS vào ô [物件名]<br><br>3. Nhập Giá bán vào ô [販売価格]<br><br>4. Click nút [登録する] | Mã BĐS: `RE-2026-TK01`<br>Tên BĐS: `パークホームズ恵比寿`<br>Giá bán: `65000000` | 1. Tạo BĐS thành công<br><br>2. Hiển thị thông báo Toast "物件情報が正常に登録されました"<br><br>3. Chuyển hướng sang màn hình chi tiết BĐS `/properties/RE-2026-TK01` | High |
```

---

### Bước 4: Tóm Tắt & Đề Xuất Hành Động Tiếp Theo

1. **Báo cáo độ bao phủ (Test Coverage Summary)**:
   - Tổng số test cases đã sinh.
   - Số lượng kịch bản theo từng nhóm (Positive / Negative / Boundary / UI).
2. **Đề xuất tích hợp**:
   - Gợi ý người dùng: *"Bạn có muốn xuất bộ testcases này lên Google Sheet của dự án không?"* (Nếu có -> sử dụng skill `google_sheets_integration`).
   - Gợi ý người dùng: *"Bạn có muốn tạo tự động script Playwright/Selenium cho các Happy Path test cases này không?"* (Nếu có -> sử dụng skill `qa_automation_engineer`).
