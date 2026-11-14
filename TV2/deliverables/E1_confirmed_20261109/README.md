# Cấu hình E1 sau xác nhận nhóm — 09/11/2026

An đã chuyển lại quyết định dùng runner An, checkpoint P đã nhận, tiêu chí tầng thủ công và quy ước XML. Xem [bản ghi xác nhận](../../docs/TEAM_CONFIRMATIONS_2026-11-09.md).

`confirmed_protocol.json` ghi cấu hình A/B/C/P, đường dẫn và SHA256 checkpoint, cùng nguồn quyết định. Confidence P/R/F1 là A=0.15, B=0.05, C=0.10, P=0.30; việc dùng P=0.30 được áp dụng theo quyết định giữ runner An hiện tại. `P_config.json` là bản mới ghi trạng thái xác nhận này; config, cache và receipt đề xuất trước đó được giữ nguyên.

Ba tầng thấp/trung bình/cao được nhóm gán thủ công qua quan sát độ sáng/màu sắc của vết nứt so với nền. Chưa có ngưỡng tương phản định lượng; không diễn giải chênh lệch metric theo tầng thành tác động nhân quả riêng của tương phản. XML chuyển đúng một lần `(xmin-1, ymin-1, xmax, ymax)` từ VOC 1-based inclusive sang 0-based half-open.

Gói giữ `status=confirmed_pending_evaluation_authorization`, `final_freeze=false`, `evaluation_authorized=false`, `authorization_evidence=null`. Quyết định cấu hình chưa cho phép mở Evaluation. Bốn CSV mẫu chỉ có header; số 27 ảnh Evaluation vẫn là số hồ sơ công bố, chưa mở kiểm lại.

`TV2/run_e1.py` là điểm chạy riêng được chuẩn bị để kiểm bằng fixture tổng hợp. CLI Development hiện có tiếp tục chặn Evaluation. Executor E1 yêu cầu đồng thời cờ cho phép rõ ràng và protocol mới đã khóa/có bằng chứng cho phép; protocol trong gói này phải bị từ chối trước khi đọc dữ liệu thật.

Sau khi kiểm executor và khóa các đầu vào, minh chứng kiểm thử/hash được ghi riêng tại `results/tv2_e1_confirmed_20261109/`. Các file trong `results/`, weights và dữ liệu nằm ngoài Git; gói này không tự chứa chúng. Không sửa inventory/receipt cũ để thay lịch sử.

Sau chỉ thị mở Evaluation rõ ràng của An mới tạo phiên bản protocol được cho chạy và mốc khóa tương ứng. Khi đó kiểm số ảnh/nhãn/tầng, tính tách biệt với Development và kích thước ảnh/XML, rồi chấm A/B/C/P theo cấu hình cố định. Kết quả E1, phân tích ít nhất 3 ca lỗi thật và bản Word/PPTX cuối còn chờ bước này; diễn tập Q02 chưa được xác nhận.
