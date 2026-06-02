## 1. Xử lý không gian hành động (Action Space)
Đầu ra của mạng Nơ-ron là $p_i \in [0, 1]$. Để mô phỏng trạng thái ngủ đông (Idle), áp dụng cơ chế Deadzone:

$$
p^{\text{eff}}_i = 
\begin{cases} 
0 & \text{nếu } p_i \le 0.05 \\ 
\frac{p_i - 0.05}{0.95} & \text{nếu } p_i > 0.05 
\end{cases}
$$

## 2. Mô hình Vô tuyến (Radio Model)
**Công suất phát thực tế (dBm):**
$$TxPower_i = 10 + p^{\text{eff}}_i \cdot (23 - 10)$$

**Suy hao đường truyền 3GPP InH (LOS):**
Với $f_c = 4.0\text{ GHz}$, suy hao đổ bóng $X_{\sigma} \sim \mathcal{N}(0, 3)$:
$$PL(d_{i,j}) = 32.4 + 17.3 \log_{10}(d_{i,j}) + 20 \log_{10}(4.0) + X_{\sigma}$$

**Mức thu tín hiệu RSRP (dBm) và quy đổi tuyến tính (mW):**
$$RSRP_{i,j} = TxPower_i - PL(d_{i,j})$$
$$P_{i,j}^{(mW)} = 10^{\frac{RSRP_{i,j}}{10}}$$

**Tỷ số Tín hiệu trên Nhiễu và Tạp âm (SINR):**
Với nhiễu nền $N_0 = -82\text{ dBm} \approx 6.3 \times 10^{-9}\text{ mW}$, và trạm phục vụ là $s$:
$$SINR_j = \frac{P_{s,j}^{(mW)}}{\sum_{k \neq s}^{12} P_{k,j}^{(mW)} + N_0^{(mW)}}$$

## 3. Mô hình Năng lượng (Energy Model)
Công suất tiêu thụ của trạm $i$ (Watt):
$$
P_{\text{total}\_i} = 
\begin{cases} 
15 & \text{nếu } p^{\text{eff}}_i = 0 \\ 
15 + p^{\text{eff}}_i \cdot (50 - 15) & \text{nếu } p^{\text{eff}}_i > 0 
\end{cases}
$$

Tổng năng lượng tiết kiệm của toàn mạng ($E_{\text{saved}}$):
$$E_{\text{saved}} = \left( 12 \cdot 50 \right) - \sum_{i=1}^{12} P_{\text{total}\_i}$$

## 4. Mô hình Lưu lượng và Ràng buộc QoS (Traffic & QoS Model)
**Dung lượng kênh truyền Shannon (Mbps):**
Với hệ số hiệu suất $\alpha = 0.6$ và băng thông $B = 200\text{ MHz}$:
$$C_j = \alpha \cdot B \cdot \log_2(1 + SINR_j)$$

**Hệ số sử dụng tài nguyên vô tuyến (PRB Usage):**
Áp dụng cơ chế kẹp (Clipping) để tránh lỗi chia cho 0:
$$PRB_{\text{usage}} = \min\left(0.999, \frac{Traffic\_Demand}{\sum C_j}\right)$$

**Độ trễ lý thuyết (Latency):**
$$Latency = \frac{T_{\text{base}}}{1 - PRB_{\text{usage}}}$$

## 5. Hàm Phần thưởng được chuẩn hóa (Normalized Reward Function)
Chuẩn hóa các giá trị về dải $[0, 1]$ để cân bằng Gradient:
$$NormE = \frac{E_{\text{saved}}}{12 \cdot (50 - 15)}$$
$$NormL = \min\left(1.0, \frac{\max(0, Latency - 50)}{100}\right)$$
$$Penalty_{\text{drop}} = \max(0, DropRate - 0.01)$$

Hàm phần thưởng tổng quát tại bước $t$:
$$r_t = w_1 \cdot NormE - w_2 \cdot NormL - w_3 \cdot Penalty_{\text{drop}}$$
*(Các trọng số $w_1, w_2, w_3$ là các hyper-parameters sẽ được tinh chỉnh trong quá trình huấn luyện).*

## 6. Mô hình Vật lý nâng cao (Advanced Physical Model)
**Đạo hàm Nhiễu nhiệt (Thermal Noise Derivation):**
Nhiễu nền không phải là một hằng số tùy ý mà được suy dẫn từ vật lý lượng tử. Nhiễu nhiệt $N_0$ phụ thuộc vào hằng số Boltzmann $k_B$, nhiệt độ môi trường $T$ (290K), băng thông $B$, và hệ số nhiễu thiết bị $NF$:
$$N_0 = 10 \log_{10}(k_B \cdot T \cdot 1000) + 10 \log_{10}(B) + NF$$
Với $10 \log_{10}(k_B T \cdot 1000) \approx -174 \text{ dBm/Hz}$, hệ thống Indoor có $B = 200\text{ MHz}$ và $NF = 9\text{ dB}$, ta có $N_0 \approx -82\text{ dBm}$.

**Hiệu ứng Suy hao nhanh (Fast Fading):**
Để mô phỏng môi trường thực tế (Realistic) nơi sóng bị tán xạ liên tục, ngoài suy hao đổ bóng (Shadow Fading), hệ thống tích hợp thêm suy hao nhanh $X_{\text{fast}}$ tuân theo phân bố Rayleigh:
$$PL(d_{i,j}) = PL_{\text{3GPP}} + X_{\sigma} + X_{\text{fast}}$$

## 7. Cơ chế Gắn kết và Phân bổ Tài nguyên (Association & Allocation)
**Gắn kết Người dùng (UE Association):**
Tại mỗi bước thời gian $t$, mỗi thiết bị UE $j$ sẽ tự động quét và kết nối với trạm phục vụ $s(j)$ cung cấp mức tín hiệu mạnh nhất:
$$s(j) = \arg\max_{i \in \{1, 2, ..., 12\}} RSRP_{i,j}$$

**Chia sẻ Băng thông (Bandwidth Sharing):**
Băng thông không được cấp phát độc quyền. Gọi $\mathcal{U}_i$ là tập hợp các người dùng kết nối vào trạm $i$, và $N_i = |\mathcal{U}_i|$ là số lượng người dùng. Băng thông được chia sẻ công bằng (Equal Resource Sharing):
$$B_j = \frac{B}{N_{s(j)}} \quad \forall j \in \mathcal{U}_{s(j)}$$
Do đó, công suất kênh truyền Shannon được hiệu chỉnh lại thực tế hơn:
$$C_j = \alpha \cdot \left( \frac{B}{N_{s(j)}} \right) \cdot \log_2(1 + SINR_j)$$

**Chỉ số Công bằng Jain (Jain's Fairness Index):**
Để đánh giá xem thuật toán AI có bỏ đói (starve) người dùng ở rìa trạm hay không, chỉ số Jain $\mathcal{J}$ được giám sát:
$$\mathcal{J} = \frac{\left( \sum_{j=1}^{U} C_j \right)^2}{U \cdot \sum_{j=1}^{U} C_j^2}$$
*($\mathcal{J} \in [\frac{1}{U}, 1]$. Càng gần 1, tài nguyên chia càng công bằng).*

## 8. Định nghĩa Quá trình Quyết định Markov (MDP Formulation)
**Chu kỳ Thời gian (Time-step Definition):**
Hệ thống vận hành theo chu kỳ rời rạc $t$. Độ phân giải thời gian (Time-step) $\Delta t = 1\text{s}$. Tại thời điểm $t$, AI quan sát môi trường, ra quyết định, và nhận kết quả tại $t + \Delta t$.

**Không gian Trạng thái (State-space Definition):**
Trạng thái quan sát của Agent tại thời điểm $t$, ký hiệu là $s_t$, là một ma trận phản ánh toàn cảnh mạng lưới. Với $N=12$ trạm, không gian trạng thái bao gồm:
$$s_t = \left[ \mathbf{PRB}_t, \mathbf{RSRP}^{\text{avg}}_t, \mathbf{UE\_Count}_t \right]$$
Trong đó, mỗi vector có kích thước $1 \times N$:
- $\mathbf{PRB}_t$: Tỷ lệ tải tài nguyên của từng trạm.
- $\mathbf{RSRP}^{\text{avg}}_t$: Chất lượng tín hiệu trung bình của các UEs trong từng Cell.
- $\mathbf{UE\_Count}_t$: Số lượng người dùng hiện tại đang bám vào từng trạm.

**Định nghĩa Tỷ lệ Rớt mạng (DropRate Formulation):**
Được định nghĩa là tỷ lệ người dùng có mức tín hiệu phục vụ thấp hơn ngưỡng duy trì kết nối ($RSRP_{\text{servingThreshold}} = -110\text{ dBm}$):
$$DropRate_t = \frac{1}{U} \sum_{j=1}^{U} \mathbf{1} \left( RSRP_{s(j), j} < -110 \right)$$
*(Hàm chỉ thị $\mathbf{1}(x)$ trả về 1 nếu điều kiện đúng, ngược lại là 0).*

## 9. Cập nhật Động học Di chuyển (UE Mobility Update)
Để tạo ra sự biến thiên liên tục về khoảng cách $d_{i,j}$, hệ thống áp dụng mô hình di chuyển Random Walk (phù hợp với kịch bản Indoor Hotspot trong không gian giới hạn $L \times W$). Tại mỗi bước thời gian $t \rightarrow t+\Delta t$, tọa độ $(x_j, y_j)$ của người dùng $j$ được cập nhật theo hệ phương trình động học:
$$x_j(t+1) = \max\left(0, \min\left(L, x_j(t) + v_j \cos(\theta_j) \Delta t\right)\right)$$
$$y_j(t+1) = \max\left(0, \min\left(W, y_j(t) + v_j \sin(\theta_j) \Delta t\right)\right)$$
Trong đó:
- $v_j \approx 0.83 \text{ m/s}$ (tương đương $3\text{ km/h}$).
- $\theta_j \sim \mathcal{U}(0, 2\pi)$ là góc di chuyển ngẫu nhiên.
- Hàm $\max, \min$ đóng vai trò làm "bức tường" (Boundary) giữ người dùng không đi xuyên qua tòa nhà.

## 10. Hiệu chỉnh Fast Fading ở Miền Tuyến Tính (Linear Domain)
Suy hao nhanh (Fast Fading) do môi trường đa đường (Multipath) tuân theo phân bố Rayleigh. Trong miền công suất tuyến tính (milliWatt), hệ số này trở thành một biến ngẫu nhiên phân bố mũ (Exponential Distribution). Công thức tính công suất thu $P_{i,j}^{(mW)}$ được hiệu chỉnh lại thành:
$$P_{i,j}^{(mW)} = 10^{\frac{RSRP_{i,j}}{10}} \cdot |h_{i,j}|^2$$
Với $|h_{i,j}|^2 \sim \text{Exp}(\lambda=1)$ là hệ số tăng ích công suất tức thời. Cơ chế này mô phỏng chân thực hiện tượng sụt sóng đột ngột dù vị trí người dùng không thay đổi nhiều.

## 11. Định nghĩa lại Tỷ lệ Rớt mạng (SINR-based DropRate)
Mức tín hiệu RSRP cao không đảm bảo chất lượng kết nối nếu nhiễu đồng kênh quá lớn. Tỷ lệ rớt mạng ($DropRate$) được tái định nghĩa chặt chẽ dựa trên ngưỡng $SINR$:
$$DropRate_t = \frac{1}{U} \sum_{j=1}^{U} \mathbf{1} \left( SINR_j < SINR_{\text{th}} \right)$$
Với $SINR_{\text{th}}$ là ngưỡng đứt gãy kết nối (thường thiết lập ở mức $-3\text{ dB}$, tương đương khoảng $0.5$ trong hệ tuyến tính). Hành động này buộc AI phải học cách "khử nhiễu" thay vì chỉ duy trì RSRP.

## 12. Hoàn thiện Không gian Trạng thái (State-space Augmentation)
Để giải quyết bài toán dao động điều khiển (Control Oscillation) và đảm bảo tính Markov, Agent cần nhận thức được quyết định công suất của chính nó ở bước thời gian liền trước. Vector trạng thái $s_t$ được mở rộng, bao gồm 4 ma trận đặc trưng ($1 \times N$):
$$s_t = \left[ \mathbf{PRB}_t, \mathbf{RSRP}^{\text{avg}}_t, \mathbf{UE\_Count}_t, \mathbf{p}^{\text{eff}}_{t-1} \right]$$
Sự hiện diện của $\mathbf{p}^{\text{eff}}_{t-1}$ giúp Mạng Critic có cơ sở tính toán chi phí chuyển đổi (Transition Cost), ép Mạng Actor học cách điều chỉnh công suất mượt mà (Smooth Tuning) thay vì bật/tắt trạm đột ngột.