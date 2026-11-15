# R04 — Danh Mục Tài Liệu Tham Khảo Học Thuật Chuẩn IEEE (Phục Vụ Báo Cáo & Thuyết Minh Đồ Án)

**Người thực hiện:** TV5 (Trần Gia Huy)  
**Môn học:** Xử lý ảnh và Thị giác máy tính (121036) — Nhóm 41  
**Đề tài:** Phát hiện vết nứt có độ tương phản thấp trên mặt đường nhựa  
**Ngày hoàn thành:** 15/11/2026 (Hoàn thành sớm trước hạn 23/11/2026)  
**Yêu cầu đề bài:** $\ge 5$ nguồn tài liệu quốc tế uy tín, có chỉ số định danh số DOI, trích dẫn chuẩn IEEE.  

---

## 1. Phân Loại Tài Liệu Tham Khảo Theo Chuyên Đề Nghiên Cứu

Tất cả các nguồn tham khảo được chọn lọc đều thuộc các tạp chí và kỷ yếu hội nghị hàng đầu thế giới (IEEE T-ITS, IEEE BigData, IEEE/CVF CVPR, IEEE IV, Wiley CACIE), phản ánh đầy đủ 5 trụ cột lý thuyết của Đề tài:

```text
                               ┌────────────────────────────────────────────────────────┐
                               │   TỔNG QUAN TÀI LIỆU NGHIÊN CỨU LIÊN QUAN (NHÓM 41)    │
                               └───────────────────────────┬────────────────────────────┘
                                                           │
        ┌──────────────────────────┬───────────────────────┴───────────────────┬──────────────────────────┐
        ▼                          ▼                                           ▼                          ▼
 ┌──────────────┐          ┌──────────────┐                            ┌──────────────┐          ┌──────────────┐
 │ Xử lý ảnh    │          │ Benchmark &  │                            │ Mạng kim tự  │          │ Cơ chế Chú ý │
 │ thích ứng    │          │ Deep Detect  │                            │ tháp đa tầng │          │ Tọa độ (CA)  │
 │ cục bộ       │          │ RDD quốc tế  │                            │ FPHBN        │          │ CVPR         │
 │ Oliveira [1] │          │ Arya [2]-[3] │                            │ Yang [4]     │          │ Hou [5]      │
 └──────────────┘          └──────────────┘                            └──────────────┘          └──────────────┘
```

---

## 2. Danh Mục Chi Tiết 6 Nguồn Tài Liệu Chuẩn IEEE

### [1] Xử lý ảnh hình thái học & Phân loại khối cục bộ (Tham chiếu Mức 0)
* **Trích dẫn chuẩn IEEE:**  
  H. Oliveira and P. L. Correia, "Automatic road crack detection and characterization," *IEEE Transactions on Intelligent Transportation Systems*, vol. 14, no. 1, pp. 155–168, Mar. 2013, doi: [10.1109/TITS.2012.2208630](https://doi.org/10.1109/TITS.2012.2208630).
* **Định danh số:** `doi:10.1109/TITS.2012.2208630` (IEEE T-ITS, Q1, IF: 8.5)
* **Vai trò trong đề tài:** Cung cấp cơ sở lý thuyết về nguyên lý thích ứng cục bộ (Local Adaptation); làm minh chứng vì sao các giải pháp phân ngưỡng cứng thất bại khi tương phản thấp ($C$).

### [2] Benchmark Hư hỏng mặt đường quy mô lớn (Chuẩn dữ liệu & Bài toán)
* **Trích dẫn chuẩn IEEE:**  
  D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, H. Omata, T. Kashiyama, and Y. Sekimoto, "Global Road Damage Detection: State-of-the-Art Solutions," in *2020 IEEE International Conference on Big Data (Big Data)*, Atlanta, GA, USA, 2020, pp. 5533–5539, doi: [10.1109/BigData50022.2020.9377790](https://doi.org/10.1109/BigData50022.2020.9377790).
* **Định danh số:** `doi:10.1109/BigData50022.2020.9377790` (IEEE BigData 2020)
* **Vai trò trong đề tài:** Chuẩn hóa hệ thống nhãn Bounding Box (D00 nứt dọc, D10 nứt ngang, D20 nứt lưới) và quy thức đánh giá COCO mAP.

### [3] Phát hiện hư hỏng mặt đường bằng Deep Learning thời gian thực
* **Trích dẫn chuẩn IEEE:**  
  H. Maeda, Y. Sekimoto, T. Seto, T. Kashiyama, and H. Omata, "Road damage detection and classification using deep neural networks with smartphone images," *Computer-Aided Civil and Infrastructure Engineering*, vol. 33, no. 12, pp. 1127–1141, Dec. 2018, doi: [10.1111/mice.12387](https://doi.org/10.1111/mice.12387).
* **Định danh số:** `doi:10.1111/mice.12387` (Wiley CACIE, Q1, IF: 10.1)
* **Vai trò trong đề tài:** Nền tảng xây dựng tập dữ liệu RDD và phân tích tính khả thi triển khai trên thiết bị di động / thiết bị biên.

### [4] Mạng kim tự tháp đặc trưng phân cấp và cơ chế Boosting mẫu khó
* **Trích dẫn chuẩn IEEE:**  
  F. Yang, L. Zhang, S. Yu, D. V. Prokhorov, X. Mei, and H. Ling, "Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection," *IEEE Transactions on Intelligent Transportation Systems*, vol. 21, no. 4, pp. 1525–1535, Apr. 2020, doi: [10.1109/TITS.2019.2910595](https://doi.org/10.1109/TITS.2019.2910595).
* **Định danh số:** `doi:10.1109/TITS.2019.2910595` (IEEE T-ITS, Q1)
* **Vai trò trong đề tài:** Chứng minh tầm quan trọng cốt tử của các tầng đặc trưng nông (low-level feature map với stride nhỏ) đối với vết nứt mảnh.

### [5] Cơ chế chú ý tọa độ định hướng cho mạng nơ-ron hiệu quả
* **Trích dẫn chuẩn IEEE:**  
  Q. Hou, D. Zhou, and J. Feng, "Coordinate Attention for Efficient Mobile Network Design," in *Proc. IEEE/CVF Conf. Comput. Vis. Pattern Recognit. (CVPR)*, 2021, pp. 13713–13722, doi: [10.1109/CVPR46437.2021.01350](https://doi.org/10.1109/CVPR46437.2021.01350).
* **Định danh số:** `doi:10.1109/CVPR46437.2021.01350` (CVPR 2021, Hội nghị A* về Thị giác máy tính)
* **Vai trò trong đề tài:** Cung cấp công thức toán học phân tách pooling 1D theo trục $X, Y$; là nền tảng cốt lõi được cấy vào tầng $P_3$ của Phương pháp $P$.

### [6] Học sâu kết hợp phân ngưỡng thích nghi cho vết nứt mặt đường
* **Trích dẫn chuẩn IEEE:**  
  R. Fan, M. J. Bocus, Y. Zhu, J. Jiao, L. Wang, F. J. Ma, S. Liu, and M. Liu, "Road Crack Detection Using Deep Convolutional Neural Network and Adaptive Thresholding," in *2019 IEEE Intelligent Vehicles Symposium (IV)*, Paris, France, 2019, pp. 474–479, doi: [10.1109/IVS.2019.8814000](https://doi.org/10.1109/IVS.2019.8814000).
* **Định danh số:** `doi:10.1109/IVS.2019.8814000` (IEEE IV 2019)
* **Vai trò trong đề tài:** Luận cứ cho sự kết hợp giữa kỹ thuật xử lý ảnh miền không gian và học sâu hiện đại.

---

## 3. Tệp BibTeX Chuẩn Hóa (`references.bib`)

Phục vụ việc trích dẫn tự động trong LaTeX, Word hoặc Zotero/Mendeley:

```bibtex
@article{oliveira2013automatic,
  author    = {Oliveira, Henrique and Correia, Paulo Lobato},
  title     = {Automatic road crack detection and characterization},
  journal   = {IEEE Transactions on Intelligent Transportation Systems},
  volume    = {14},
  number    = {1},
  pages     = {155--168},
  year      = {2013},
  publisher = {IEEE},
  doi       = {10.1109/TITS.2012.2208630}
}

@inproceedings{arya2020global,
  author    = {Arya, Deeksha and Maeda, Hiroya and Ghosh, Sanjay Kumar and Toshniwal, Durga and Omata, Hiroshi and Kashiyama, Takehiro and Sekimoto, Yoshihide},
  title     = {Global Road Damage Detection: State-of-the-Art Solutions},
  booktitle = {2020 IEEE International Conference on Big Data (Big Data)},
  pages     = {5533--5539},
  year      = {2020},
  doi       = {10.1109/BigData50022.2020.9377790}
}

@article{maeda2018road,
  author    = {Maeda, Hiroya and Sekimoto, Yoshihide and Seto, Toshikazu and Kashiyama, Takehiro and Omata, Hiroshi},
  title     = {Road damage detection and classification using deep neural networks with smartphone images},
  journal   = {Computer-Aided Civil and Infrastructure Engineering},
  volume    = {33},
  number    = {12},
  pages     = {1127--1141},
  year      = {2018},
  doi       = {10.1111/mice.12387}
}

@article{yang2020feature,
  author    = {Yang, Fan and Zhang, Lei and Yu, Sijia and Prokhorov, Danil V. and Mei, Xue and Ling, Haibin},
  title     = {Feature Pyramid and Hierarchical Boosting Network for Pavement Crack Detection},
  journal   = {IEEE Transactions on Intelligent Transportation Systems},
  volume    = {21},
  number    = {4},
  pages     = {1525--1535},
  year      = {2020},
  publisher = {IEEE},
  doi       = {10.1109/TITS.2019.2910595}
}

@inproceedings{hou2021coordinate,
  author    = {Hou, Qibin and Zhou, Daquan and Feng, Jiashi},
  title     = {Coordinate Attention for Efficient Mobile Network Design},
  booktitle = {Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition (CVPR)},
  pages     = {13713--13722},
  year      = {2021},
  doi       = {10.1109/CVPR46437.2021.01350}
}

@inproceedings{fan2019road,
  author    = {Fan, Rui and Bocus, Mohammud Junaid and Zhu, Yilong and Jiao, Jianhao and Wang, Luwei and Ma, Fang J. and Liu, Shanshan and Liu, Ming},
  title     = {Road Crack Detection Using Deep Convolutional Neural Network and Adaptive Thresholding},
  booktitle = {2019 IEEE Intelligent Vehicles Symposium (IV)},
  pages     = {474--479},
  year      = {2019},
  doi       = {10.1109/IVS.2019.8814000}
}
```
