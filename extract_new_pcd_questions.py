import json
import os
import re
from collections import Counter

OUTPUT_PATH = r"C:\Users\LENOVO\Desktop\Kiệt (1)\PCD\questions_new_phap_che_duoc.json"
WEB_PAYLOAD_PATH = r"C:\Users\LENOVO\Desktop\Kiệt (1)\PCD\pcd_data_payload.json"
SOURCE_PDF_NAME = "phap-che-duoc_compress.pdf"

CHAPTER_NAMES = {
    1: "Chương 1: Luật Dược 2016 & NĐ 54/2017",
    3: "Chương 3: Quy định đăng ký lưu hành thuốc (TT 32/2018)",
    5: "Chương 5: Danh mục thuốc thiết yếu (TT 19/2018)",
    6: "Chương 6: Đơn thuốc & Kê đơn ngoại trú (TT 52/2017)",
    7: "Chương 7: Danh mục thuốc không kê đơn (TT 07/2017)",
    8: "Chương 8: Danh mục thuốc độc & NL độc (TT 06/2017)",
    9: "Chương 9: Thuốc & NL phải kiểm soát đặc biệt (TT 20/2017)",
}

# Exact 47 new questions from phap-che-duoc_compress.pdf missing from the current 345-question web bank.
# Preserves exact prompt & answer Đ from source PDF (cleaning only obvious OCR/typing glitches)
# and pairs original T1/T2/T3 (where available) or lecturer-authored Pharmacy Law distractors.
NEW_QUESTIONS_RAW = [
    # ==================== CHƯƠNG 1 (PDF Ch1 -> Web Ch1) — 30 câu ====================
    # --- Thông hiểu (Q44–Q55, trừ Q56 trùng web id:44) ---
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 8,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 44,
        "distractorSource": "lecturer_authored",
        "prompt": "Chương nào trong Luật Dược 2016 nói về những điều kiện để khi đọc Luật diễn giải cho dễ hiểu để vận dụng vào thực tiễn?",
        "options": ["Chương I", "Chương II", "Chương III", "Chương IV"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 8,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 45,
        "distractorSource": "lecturer_authored",
        "prompt": "Chương nào trong Luật Dược 2016 nói về những điều kiện để khi đọc Luật diễn giải cho dễ hiểu để vận dụng vào thực tiễn?",
        "options": ["Chương I", "Chương II", "Chương III", "Chương IV"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 8,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 46,
        "distractorSource": "lecturer_authored",
        "prompt": "Mục tiêu lớn nhất mang tính bao quát thể hiện tại Chương nào trong Luật Dược 2016?",
        "options": ["Chương I", "Chương II", "Chương V", "Chương XIII"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 8,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 47,
        "distractorSource": "mixed_pdf_3_plus_1",
        "prompt": "Chương nào trong Luật Dược 2016 đưa ra những nguyên tắc lựa chọn những người có đủ điều kiện tham gia thị trường Dược phẩm?",
        "options": ["Chương III", "Chương IV", "Chương V", "Chương II"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 48,
        "distractorSource": "lecturer_authored",
        "prompt": "Chương nào trong Luật Dược 2016 đưa ra những nguyên tắc cho phép tổ chức tham gia thị trường Dược phẩm?",
        "options": ["Chương II", "Chương III", "Chương IV", "Chương V"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 49,
        "distractorSource": "lecturer_authored",
        "prompt": "Chương nào trong Luật Dược 2016 đưa ra những nguyên tắc cho phép tổ chức tham gia thị trường Dược phẩm?",
        "options": ["Chương II", "Chương III", "Chương IV", "Chương V"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 50,
        "distractorSource": "lecturer_authored",
        "prompt": "Bản chất của chương III trong Luật Dược 2016 là gì?",
        "options": [
            "Toàn bộ hồ sơ, điều kiện, thủ tục của cá nhân muốn và được phép tham gia thị trường Dược phẩm",
            "Toàn bộ hồ sơ, điều kiện, thủ tục của tổ chức muốn và được phép tham gia thị trường Dược phẩm",
            "Quá trình thành phẩm và nguyên liệu làm thuốc lưu hành trong thị trường dược phẩm",
            "Chính sách của Nhà nước về dược và định hướng phát triển công nghiệp dược Việt Nam",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 51,
        "distractorSource": "lecturer_authored",
        "prompt": "Bản chất của chương IV trong Luật Dược 2016 là gì?",
        "options": [
            "Toàn bộ hồ sơ, điều kiện, thủ tục của tổ chức muốn và được phép tham gia thị trường Dược phẩm",
            "Toàn bộ hồ sơ, điều kiện, thủ tục của cá nhân muốn và được phép tham gia thị trường Dược phẩm",
            "Quá trình thành phẩm và nguyên liệu làm thuốc lưu hành trong thị trường dược phẩm",
            "Quy định về kê đơn, sử dụng thuốc hợp lý và hoạt động dược lâm sàng tại cơ sở khám chữa bệnh",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 52,
        "distractorSource": "lecturer_authored",
        "prompt": "Bản chất của chương V trong Luật Dược 2016 là gì?",
        "options": [
            "Quá trình thành phẩm và nguyên liệu làm thuốc lưu hành trong thị trường dược phẩm",
            "Toàn bộ hồ sơ, điều kiện, thủ tục của cá nhân muốn và được phép tham gia thị trường Dược phẩm",
            "Toàn bộ hồ sơ, điều kiện, thủ tục của tổ chức muốn và được phép tham gia thị trường Dược phẩm",
            "Quy định về quản lý chất lượng, tiêu chuẩn kỹ thuật và kiểm nghiệm thuốc, nguyên liệu làm thuốc",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 53,
        "distractorSource": "lecturer_authored",
        "prompt": "Vai trò của Thầy thuốc (bác sĩ) thể hiện lớn nhất trong chương nào của Luật Dược 2016 là gì?",
        "options": ["Chương VII", "Chương III", "Chương VIII", "Chương IX"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 54,
        "distractorSource": "lecturer_authored",
        "prompt": "Trong Luật dược 2016, “Nghiên cứu sản xuất nguyên liệu làm thuốc từ nguồn dược liệu sẵn có tại Việt Nam để phục vụ công nghiệp bào chế, sản xuất thuốc dược liệu, thuốc cổ truyền” là một trong bốn lĩnh vực như thế nào trong chiến lược phát triển công nghiệp dược?",
        "options": ["Ưu tiên", "Khuyến khích", "Hạn chế", "Bắt buộc"],
    },
    {
        "chapter": 1,
        "difficulty": "Trung bình",
        "sourcePage": 9,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 55,
        "distractorSource": "lecturer_authored",
        "prompt": "Tại chương III của Nghị định 131/2020/NĐ – CP của Chính phủ quy định về Tổ chức, hoạt động dược lâm sàng của cơ sở khám bệnh, chữa bệnh nêu hoạt động dược lâm sàng tại mấy khu vực trong lĩnh vực dược?",
        "options": ["4", "2", "3", "5"],
    },
    # --- Vận dụng (Q72–Q89) ---
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 12,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 72,
        "distractorSource": "lecturer_authored",
        "prompt": "Vai trò của dược sĩ tư vấn sử dụng thuốc tại bệnh viện thể hiện lớn nhất trong chương nào của Luật Dược 2016 là gì?",
        "options": ["Chương IX", "Chương VII", "Chương X", "Chương VIII"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 12,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 73,
        "distractorSource": "lecturer_authored",
        "prompt": "Vai trò của công tác dược chính tại khoa dược bệnh viện thể hiện lớn nhất trong chương nào của Luật Dược 2016 là gì?",
        "options": ["Chương X", "Chương VIII", "Chương IX", "Chương XI"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 12,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 74,
        "distractorSource": "lecturer_authored",
        "prompt": "Dược điển và những công việc liên quan tới sử dụng dược điển, chất chuẩn được biểu thị quy định trong chương nào của Luật Dược 2016",
        "options": ["Chương XII", "Chương X", "Chương XI", "Chương XIII"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 12,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 75,
        "distractorSource": "lecturer_authored",
        "prompt": "Đấu thầu thuốc có liên quan trực tiếp tới chương nào của Luật Dược 2016?",
        "options": ["Chương XIII", "Chương V", "Chương XI", "Chương XII"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 76,
        "distractorSource": "lecturer_authored",
        "prompt": "Chương nào trong Luật Dược 2016 liên quan tới triển khai đưa Luật dược đi vào cuộc sống?",
        "options": ["Chương XIII", "Chương XI", "Chương XII", "Chương XIV"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 77,
        "distractorSource": "lecturer_authored",
        "prompt": "Nghị định và Thông tư nào là sự tiếp theo của Luật Dược 2016 để triển khai đưa Luật dược đi vào cuộc sống?",
        "options": [
            "Nghị định 54/2017/NĐ-CP và Thông tư 20/2018/TT-BYT",
            "Nghị định 155/2018/NĐ-CP và Thông tư 32/2018/TT-BYT",
            "Nghị định 54/2017/NĐ-CP và Thông tư 02/2018/TT-BYT",
            "Nghị định 131/2020/NĐ-CP và Thông tư 52/2017/TT-BYT",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 78,
        "distractorSource": "lecturer_authored",
        "prompt": "Theo quy định tại Nghị định 54/2017/NĐ-CP, thặng số của thuốc Albendazol với biệt dược Zentel, vỉ 1 viên/hộp có giá bán lẻ là 13.000 VNĐ là bao nhiêu khi bán tại nhà thuốc bệnh viện?",
        "options": ["7%", "5%", "10%", "15%"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 79,
        "distractorSource": "lecturer_authored",
        "prompt": "Theo quy định tại Nghị định 54/2017/NĐ-CP, giá bán lẻ của một hộp zinat 500 mg gồm 10 viên là 214.000 VNĐ tại một nhà thuốc bệnh viện. Vậy giá nhập thấp nhất của hộp thuốc này là bao nhiêu VNĐ?",
        "options": ["200.000 VNĐ", "194.545 VNĐ", "203.810 VNĐ", "186.087 VNĐ"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 80,
        "distractorSource": "lecturer_authored",
        "prompt": "Vì sao trong chương II của Luật dược 2016 đã đề ra nội dung “Phát triển nguồn dược liệu, vùng nuôi trồng dược liệu; bảo tồn nguồn gen và phát triển những loài, chủng loại dược liệu quý, hiếm, đặc hữu”?",
        "options": [
            "Xác định đây thuộc 1 trong 4 lĩnh vực ưu tiên trong phát triển công nghiệp dược Việt Nam",
            "Xác định đây là điều kiện bắt buộc để cấp chứng chỉ hành nghề dược tại Việt Nam",
            "Xác định đây là quy định xử phạt vi phạm hành chính đối với cơ sở trồng dược liệu",
            "Xác định đây là nội dung quản lý giá thuốc kê khai và đấu thầu thuốc tại bệnh viện",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 81,
        "distractorSource": "lecturer_authored",
        "prompt": "Vì sao trong chương II của Luật dược 2016, có ghi “Các hình thức ưu đãi đầu tư và hỗ trợ đầu tư cho lĩnh vực ưu tiên phát triển công nghiệp dược được thực hiện theo quy định của pháp luật về đầu tư”?",
        "options": [
            "Xác định đây thuộc 1 trong 4 lĩnh vực ưu tiên trong phát triển công nghiệp dược Việt Nam",
            "Xác định đây là tiêu chí phân loại thuốc kê đơn và thuốc không kê đơn trên thị trường",
            "Xác định đây là thủ tục cấp giấy đăng ký lưu hành thuốc hóa dược và sinh phẩm",
            "Xác định đây là quy định về dự trữ quốc gia đối với thuốc phòng chống dịch bệnh",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 82,
        "distractorSource": "lecturer_authored",
        "prompt": "Nội dung nào dưới đây phù hợp với điều 7 trong Luật Dược 2016 mà một bệnh viện đã vận dụng",
        "options": [
            "Triển khai quản lý sử dụng kháng sinh",
            "Tự ban hành danh mục thuốc thiết yếu riêng cho địa phương",
            "Bán thuốc kê đơn cho người dân không cần đơn của bác sĩ",
            "Tự ý thay thế thuốc trong đơn bằng thuốc không rõ nguồn gốc",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 83,
        "distractorSource": "lecturer_authored",
        "prompt": "Khái niệm nào sau đây là duy nhất đúng?",
        "options": [
            "Giá bán lẻ thuốc là giá bán trực tiếp cho người mua thuốc tại các cơ sở bán lẻ thuốc",
            "Giá bán lẻ thuốc là giá bán buôn tối đa do cơ sở nhập khẩu kê khai với Bộ Y tế",
            "Giá bán lẻ thuốc là toàn bộ chi phí sản xuất thuốc cộng với chi phí quản lý doanh nghiệp",
            "Giá bán lẻ thuốc là giá trúng thầu cung ứng thuốc vào các cơ sở khám chữa bệnh công lập",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 13,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 84,
        "distractorSource": "lecturer_authored",
        "prompt": "Tại chương IV của Nghị định 131/2020/NĐ – CP của Chính phủ quy định về Tổ chức, hoạt động dược lâm sàng của cơ sở khám bệnh, chữa bệnh thì những điều nào cùng nói về quản trị cấp trung gian trong hoạt động dược lâm sàng?",
        "options": [
            "Điều 11 và điều 12",
            "Điều 9 và điều 10",
            "Điều 13 và điều 14",
            "Điều 14 và điều 15",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 14,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 85,
        "distractorSource": "lecturer_authored",
        "prompt": "Điều nào trong Nghị định 131/2020/NĐ – CP của Chính phủ quy định về Tổ chức, hoạt động dược lâm sàng của cơ sở khám bệnh, chữa bệnh ghi rõ việc triển khai của các nguồn nhân lực có trách nhiệm trực tiếp đến hoạt động dược lâm sàng?",
        "options": ["Điều 15", "Điều 10", "Điều 11", "Điều 12"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 14,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 86,
        "distractorSource": "lecturer_authored",
        "prompt": "Quản trị cấp cao có trách nhiệm quản trị các hoạt động dược lâm sàng theo Nghị định 131/2020/NĐ – CP của Chính phủ quy định về Tổ chức, hoạt động dược lâm sàng của cơ sở khám bệnh, chữa bệnh được thể hiện tại điều nào?",
        "options": ["Điều 10", "Điều 4", "Điều 12", "Điều 15"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 14,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 87,
        "distractorSource": "lecturer_authored",
        "prompt": "Chương 3 của Luật Dược năm 2016 đã được vận dụng vào Điều nào trong Nghị định 131/2020/NĐ – CP của Chính phủ quy định về Tổ chức, hoạt động dược lâm sàng của cơ sở khám bệnh, chữa bệnh?",
        "options": ["Điều 4", "Điều 10", "Điều 12", "Điều 15"],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 14,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 88,
        "distractorSource": "lecturer_authored",
        "prompt": "Một người muốn kinh doanh thuốc chữa bệnh dưới danh nghĩa một doanh nghiệp nhưng chưa biết làm thế nào. Anh chị hãy chỉ ra 3 chương thiết thực nhất của Luật dược 2016 liên quan tới ý tưởng muốn kinh doanh của người đó?",
        "options": [
            "Chương III, Chương IV, Chương V",
            "Chương I, Chương II, Chương III",
            "Chương VI, Chương VII, Chương VIII",
            "Chương IX, Chương X, Chương XI",
        ],
    },
    {
        "chapter": 1,
        "difficulty": "Khó",
        "sourcePage": 14,
        "sourcePdfChapter": 1,
        "sourcePdfQuestion": 89,
        "distractorSource": "lecturer_authored",
        "prompt": "Hoạt động thanh tra dược được tiến hành rà soát các hoạt động của tổ chức, cá nhân quy định trong một số nội dung tại Luật dược, nghị định, thông tư liên quan tới hoạt động dược nhằm giúp các cá nhân và tổ chức không vi phạm các nội dung nào sau đây:",
        "options": [
            "Điều cấm không được làm, làm trái quy định, tự ý làm những điều pháp luật chưa quy định",
            "Chỉ kiểm tra việc kê khai giá bán lẻ thuốc tại các nhà thuốc bệnh viện công lập",
            "Chỉ rà soát bằng cấp chuyên môn của người phụ trách bán lẻ tại quầy thuốc",
            "Chỉ hướng dẫn doanh nghiệp lập hồ sơ đăng ký gia hạn số đăng ký lưu hành thuốc",
        ],
    },

    # ==================== CHƯƠNG 3 (PDF Ch2 -> Web Ch3, TT 32/2018) — 2 câu ====================
    {
        "chapter": 3,
        "difficulty": "Khó",
        "sourcePage": 25,
        "sourcePdfChapter": 2,
        "sourcePdfQuestion": 51,
        "distractorSource": "lecturer_authored",
        "prompt": "Công ty A sản xuất bột Azytromycin cung cấp cho nhà máy B để sản xuất viên nang Azytromycin 500 mg. Công ty A được xếp vào loại doanh nghiệp nào?",
        "options": [
            "Cơ sở sản xuất nguyên liệu làm thuốc",
            "Cơ sở sản xuất thuốc thành phẩm",
            "Cơ sở bán buôn thuốc thành phẩm",
            "Cơ sở kinh doanh dịch vụ bảo quản thuốc",
        ],
    },
    {
        "chapter": 3,
        "difficulty": "Khó",
        "sourcePage": 25,
        "sourcePdfChapter": 2,
        "sourcePdfQuestion": 52,
        "distractorSource": "lecturer_authored",
        "prompt": "Công ty Dược A sản xuất cho công ty dược B viên nang có thành phần hoạt chất là X. Công ty A phải làm những công việc gì trong sản xuất sản phẩm trên?",
        "options": [
            "Ký hợp đồng sản xuất thuốc X với công ty B, nhận mọi thông tin pháp lý về công ty A, nhận Hồ sơ đăng ký thuốc đã được phê duyệt X của công ty A, báo cáo Cục Quản lý dược, rồi sản xuất, lưu trữ, đảm bảo chất lượng thuốc X theo đúng quy định",
            "Chỉ cần nhận nguyên liệu từ công ty B và tiến hành dập viên, đóng gói mà không cần ký hợp đồng hay báo cáo Cục Quản lý Dược",
            "Tự ý thay đổi công thức bào chế và quy cách đóng gói thuốc X mà không cần theo hồ sơ đăng ký đã được phê duyệt",
            "Chỉ chịu trách nhiệm giao bán sản phẩm trực tiếp ra thị trường bán lẻ thay cho công ty B và không phải lưu mẫu hay kiểm nghiệm",
        ],
    },

    # ==================== CHƯƠNG 5 (PDF Ch4 -> Web Ch5, TT 19/2018) — 3 câu ====================
    {
        "chapter": 5,
        "difficulty": "Khó",
        "sourcePage": 36,
        "sourcePdfChapter": 4,
        "sourcePdfQuestion": 18,
        "distractorSource": "original_pdf_4_options",
        "prompt": "Tại một bệnh viện có sử dụng các danh mục thuốc sau: Danh mục thuốc trúng thầu, danh mục thuốc kê đơn, danh mục thuốc không kê đơn, danh mục thuốc gây nghiện, danh mục thuốc hướng thần, danh mục thuốc độc. Sau khi sử dụng các thuốc từ các danh mục trên ta liệt kê được một danh mục thuốc có tên gọi là",
        "options": [
            "Danh mục thuốc sử dụng",
            "Danh mục thuốc thiết yếu",
            "Danh mục thuốc Bệnh viện",
            "Danh mục thuốc tối cần",
        ],
    },
    {
        "chapter": 5,
        "difficulty": "Khó",
        "sourcePage": 37,
        "sourcePdfChapter": 4,
        "sourcePdfQuestion": 19,
        "distractorSource": "lecturer_authored",
        "prompt": "Một người báo cáo tình trạng tồn trữ thuốc tại bệnh viện đã đưa ra danh mục thuốc nào sau đây là đúng",
        "options": [
            "Danh mục thuốc đảm bảo đáp ứng trong một thời gian nhất định theo quy định",
            "Danh mục các thuốc đã hết hạn sử dụng chờ tiêu hủy tại kho bệnh viện",
            "Danh mục thuốc chỉ dùng để tham gia triển lãm, hội chợ và làm mẫu đăng ký",
            "Danh mục thực phẩm bảo vệ sức khỏe và mỹ phẩm bán ngoài nhà thuốc",
        ],
    },
    {
        "chapter": 5,
        "difficulty": "Khó",
        "sourcePage": 37,
        "sourcePdfChapter": 4,
        "sourcePdfQuestion": 20,
        "distractorSource": "lecturer_authored",
        "prompt": "Một người được giao nhiệm vụ xây dựng kho thuốc để tồn trữ thuốc, người đó đã xây dựng các yếu tố nào sau là đúng",
        "options": [
            "Diện tích kho, không gian kho, địa điểm kho, phòng chống thảm họa, cách đặt giá kệ, cách sắp xếp thuốc, các yếu tố đảm bảo môi trường kho, nhân lực, vận chuyển thuốc.",
            "Chỉ cần chọn địa điểm kho gần khu dân cư đông đúc mà không cần tính diện tích, giá kệ hay kiểm soát nhiệt độ, độ ẩm",
            "Chỉ cần trang bị giá kệ và tuyển nhân lực giao hàng, không cần các biện pháp phòng chống thảm họa và bảo đảm môi trường kho",
            "Chỉ tập trung thiết kế khu vực trưng bày bán lẻ bên ngoài và không cần quy trình sắp xếp hay vận chuyển thuốc",
        ],
    },

    # ==================== CHƯƠNG 6 (PDF Ch5 -> Web Ch6, TT 52/2017) — 6 câu ====================
    {
        "chapter": 6,
        "difficulty": "Khó",
        "sourcePage": 43,
        "sourcePdfChapter": 5,
        "sourcePdfQuestion": 32,
        "distractorSource": "lecturer_authored",
        "prompt": "Có mấy thuốc trong 5 thuốc sau đây phải thực hiện tuân thủ theo thông tư 52/2017/TT-BYT của Bộ Y tế: Ampicilin 500 mg, Diclofenac 25 mg, Acetaminophen 500 mg, efferalgan – codein (30mg), furocemide 40 mg.",
        "options": ["3", "2", "4", "5"],
    },
    {
        "chapter": 6,
        "difficulty": "Khó",
        "sourcePage": 44,
        "sourcePdfChapter": 5,
        "sourcePdfQuestion": 33,
        "distractorSource": "lecturer_authored",
        "prompt": "Có mấy thuốc trong 5 thuốc sau đây phải thực hiện tuân thủ theo thông tư 07/2017/TT-BYT của Bộ Y tế: Azytromycine 500 mg, Metronidazol 250 mg, Acetaminophen 500 mg, efferalgan – codein (30mg), Nifedipine 20 mg.",
        "options": ["1", "2", "3", "4"],
    },
    {
        "chapter": 6,
        "difficulty": "Khó",
        "sourcePage": 44,
        "sourcePdfChapter": 5,
        "sourcePdfQuestion": 34,
        "distractorSource": "lecturer_authored",
        "prompt": "Có mấy loại đơn thuốc áp dụng cho các thuốc sau đây: Morphine 10 mg/ống 1ml; diazepam 5mg, pethidine 100 mg/ống 1 ml",
        "options": ["2", "1", "3", "4"],
    },
    {
        "chapter": 6,
        "difficulty": "Khó",
        "sourcePage": 44,
        "sourcePdfChapter": 5,
        "sourcePdfQuestion": 35,
        "distractorSource": "lecturer_authored",
        "prompt": "Thuốc nào dưới đây khi mua theo đơn phải ghi bằng chữ về số lượng: Diazepam; Morphine; Cefriaxone; Cloramphenicol, Rifamycine, Diclofenac",
        "options": ["Morphine", "Diazepam", "Cefriaxone", "Diclofenac"],
    },
    {
        "chapter": 6,
        "difficulty": "Khó",
        "sourcePage": 44,
        "sourcePdfChapter": 5,
        "sourcePdfQuestion": 36,
        "distractorSource": "lecturer_authored",
        "prompt": "Một bác sĩ kê đơn thuốc trên một đơn có 2 liên cho bệnh nhân A mắc chứng co giật là bé 6 tuổi có nội dung về thuốc: Phenobarbital 100 mg x 10 viên, sau đó ký tên ghi rõ họ tên bác sĩ. Bác sĩ kê đơn trên mắc mấy lỗi",
        "options": ["3", "1", "2", "4"],
    },
    {
        "chapter": 6,
        "difficulty": "Khó",
        "sourcePage": 44,
        "sourcePdfChapter": 5,
        "sourcePdfQuestion": 37,
        "distractorSource": "lecturer_authored",
        "prompt": "Một bác sĩ kê đơn thuốc trên một đơn có 2 liên cho bệnh nhân A mắc chứng co giật là bé 6 tuổi có nội dung về thuốc: Phenobarbital 100 mg x 10 viên, sau đó ký tên ghi rõ họ tên bác sĩ. Bác sĩ kê đơn trên mắc đồng thời những lỗi nào sau đây:",
        "options": [
            "Sai đơn thuốc, sai hàm lượng cho bệnh nhân là trẻ em, không ghi ngày khám và chưa ghi cách dùng",
            "Đúng mẫu đơn thuốc hướng thần, chỉ thiếu địa chỉ tạm trú của người bệnh",
            "Chỉ thiếu số chứng minh nhân dân của người giám hộ, còn mẫu đơn và liều dùng đã đúng",
            "Không mắc lỗi về mẫu đơn và liều dùng vì đã có đủ 2 liên và chữ ký rõ họ tên bác sĩ",
        ],
    },

    # ==================== CHƯƠNG 7 (PDF Ch6 -> Web Ch7, TT 07/2017) — 2 câu ====================
    {
        "chapter": 7,
        "difficulty": "Khó",
        "sourcePage": 47,
        "sourcePdfChapter": 6,
        "sourcePdfQuestion": 18,
        "distractorSource": "lecturer_authored",
        "prompt": "Có bao nhiêu thuốc có tên dưới đây không phải thực hiện theo thông tư 07/2017/TT-BYT: Diclofenac, albendazole, ibuprofen, hoạt huyết dưỡng não, glucophace, gentamycine",
        "options": ["3", "2", "4", "5"],
    },
    {
        "chapter": 7,
        "difficulty": "Khó",
        "sourcePage": 47,
        "sourcePdfChapter": 6,
        "sourcePdfQuestion": 19,
        "distractorSource": "lecturer_authored",
        "prompt": "Viết thứ tự các thuốc dưới đây không phải thực hiện theo thông tư 07/2017/TT-BYT: Diclofenac, albendazole, ibuprofen, hoạt huyết dưỡng não, amlodipine, gentamycine",
        "options": [
            "Diclofenac, amlodipine, gentamycine",
            "Albendazole, ibuprofen, hoạt huyết dưỡng não",
            "Diclofenac, albendazole, amlodipine",
            "Ibuprofen, amlodipine, gentamycine",
        ],
    },

    # ==================== CHƯƠNG 8 (PDF Ch7 -> Web Ch8, TT 06/2017) — 2 câu ====================
    {
        "chapter": 8,
        "difficulty": "Khó",
        "sourcePage": 50,
        "sourcePdfChapter": 7,
        "sourcePdfQuestion": 14,
        "distractorSource": "lecturer_authored",
        "prompt": "Sau khi có đơn kiện của người nhà bệnh nhân về việc bác sĩ sử dụng thuốc cho người nhà họ quá liều độc gây tai biến cho bệnh nhân. Thanh tra sở y tế đã vào cuộc để thanh tra. Đây là loại thanh tra gì?",
        "options": [
            "Thanh tra khi có thông tin mới",
            "Thanh tra định kỳ hằng năm theo kế hoạch",
            "Thanh tra tiền kiểm trước khi cấp phép hoạt động",
            "Thanh tra tự nguyện do cơ sở khám chữa bệnh tự rà soát",
        ],
    },
    {
        "chapter": 8,
        "difficulty": "Khó",
        "sourcePage": 50,
        "sourcePdfChapter": 7,
        "sourcePdfQuestion": 15,
        "distractorSource": "lecturer_authored",
        "prompt": "Sau khi có đơn kiện của người nhà bệnh nhân về việc bác sĩ sử dụng thuốc A cho người nhà họ quá liều độc gây tai biến cho bệnh nhân. Thanh tra Dược thuộc sở y tế đã vào cuộc để thanh tra với nội dung có thể là gì",
        "options": [
            "Quy trình sử dụng thuốc độc A theo đúng hướng dẫn điều trị không; Tình trạng thuốc A khi đem sử dụng. Tiền sử sử dụng thuốc A của người bệnh; Tương tác thuốc trong kê đơn các thuốc sử dụng cùng thuốc A.",
            "Chỉ kiểm tra bảng giá niêm yết bán lẻ thuốc A tại quầy thuốc ngoài khuôn viên bệnh viện",
            "Chỉ kiểm tra bằng tốt nghiệp đại học và chứng chỉ hành nghề của người giao hàng vận chuyển thuốc",
            "Chỉ kiểm tra mẫu thiết kế bao bì trung gian và màu sắc chữ in trên nhãn phụ của thuốc A",
        ],
    },

    # ==================== CHƯƠNG 9 (PDF Ch8 -> Web Ch9, TT 20/2017) — 2 câu ====================
    {
        "chapter": 9,
        "difficulty": "Khó",
        "sourcePage": 60,
        "sourcePdfChapter": 8,
        "sourcePdfQuestion": 40,
        "distractorSource": "original_pdf_4_options",
        "prompt": "Một dược sĩ được giám đốc bệnh viện giao nhiệm vụ vận chuyển thuốc Seduxen 10 mg/2ml (diazepham) và morphin 10 mg/1ml. Trên đường vận chuyển bị mất hóa đơn, vội vã điện thoại báo cáo giám đốc bệnh viện nên vô tình đi vào đường ngược chiều và bị cảnh sát giao thông giữ lại và đưa về đồn sau khi phát hiện chở 2 thuốc trên. Nhiệm vụ đầu tiên của dược sĩ này là gì?",
        "options": [
            "Yêu cầu cảnh sát giao thông lập biên bản đảm bảo lô hàng không bị xâm phạm, mất mát",
            "Yêu cầu chở lô hàng về bệnh viện để minh chứng mua thuốc cho bệnh viện",
            "Yêu cầu được chở về công ty dược bán hai thuốc trên để làm minh chứng mua thuốc cho bệnh viện",
            "Yêu cầu nộp phạt lệ phí do vi phạm luật giao thông",
        ],
    },
    {
        "chapter": 9,
        "difficulty": "Khó",
        "sourcePage": 61,
        "sourcePdfChapter": 8,
        "sourcePdfQuestion": 41,
        "distractorSource": "lecturer_authored",
        "prompt": "Một dược sĩ được giám đốc bệnh viện giao nhiệm vụ vận chuyển thuốc Pethidine 100 mg/2ml và morphin 10 mg/1ml. Trên đường vận chuyển bị mất hóa đơn, vội vã điện thoại báo cáo giám đốc bệnh viện nên vô tình đi vào đường ngược chiều và bị cảnh sát giao thông giữ lại và đưa về đồn sau khi phát hiện chở 2 thuốc trên. Nhiệm vụ của dược sĩ này là gì?",
        "options": [
            "Yêu cầu cảnh sát giao thông lập biên bản đảm bảo lô hàng không bị xâm phạm, mất mát, giải trình sự việc, nộp phạt lỗi vi phạm luật giao thông đường bộ và chờ Công an điều tra giải quyết",
            "Tự ý mang lô thuốc rời khỏi đồn cảnh sát quay về bệnh viện ngay mà không cần lập biên bản",
            "Giao nộp toàn bộ lô thuốc để tiêu hủy ngay tại chỗ nhằm tránh bị điều tra nguồn gốc thuốc",
            "Chỉ nộp phạt lỗi đi vào đường ngược chiều rồi tiếp tục vận chuyển thuốc về khoa dược không cần giải trình hóa đơn",
        ],
    },
]


def main():
    with open(WEB_PAYLOAD_PATH, encoding="utf-8") as f:
        web_data = json.load(f)
    web_qs = web_data if isinstance(web_data, list) else (
        web_data.get("rawQuestions") or web_data.get("RAW_QUESTIONS") or web_data.get("questions")
    )
    start_id = max(q["id"] for q in web_qs) + 1

    output = []
    for idx, item in enumerate(NEW_QUESTIONS_RAW):
        ch = item["chapter"]
        diff = item["difficulty"]
        output.append(
            {
                "id": start_id + idx,
                "type": "mcq",
                "chapter": ch,
                "chapterName": CHAPTER_NAMES[ch],
                "category": f"Mức độ {diff}",
                "difficulty": diff,
                "sourcePage": item["sourcePage"],
                "sourcePdf": SOURCE_PDF_NAME,
                "sourcePdfChapter": item["sourcePdfChapter"],
                "sourcePdfQuestion": item["sourcePdfQuestion"],
                "distractorSource": item["distractorSource"],
                "prompt": re.sub(r"\s+", " ", item["prompt"]).strip(),
                "options": [re.sub(r"\s+", " ", o).strip() for o in item["options"]],
                "correct": 0,
            }
        )

    # Validation checks
    errors = []
    web_prompts_norm = {
        re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", q["prompt"].lower())).strip(): q["id"]
        for q in web_qs
    }

    for q in output:
        ctx = f"id={q['id']} (PDF Ch{q['sourcePdfChapter']} Q{q['sourcePdfQuestion']})"
        if len(q["options"]) != 4:
            errors.append(f"{ctx}: expected 4 options, got {len(q['options'])}")
        if len(set(q["options"])) != 4:
            errors.append(f"{ctx}: duplicate option in {q['options']}")
        if any(not o for o in q["options"]):
            errors.append(f"{ctx}: empty option")
        if q["correct"] != 0:
            errors.append(f"{ctx}: correct != 0")
        blob = json.dumps(q, ensure_ascii=False)
        for bad in ("\u01a3", "\u01a2", "Diều ", "vận đụng", "giữa lại", "thức tự", "TT- BYT", "các các"):
            if bad in blob:
                errors.append(f"{ctx}: residual bad pattern {bad!r}")
        np = re.sub(r"\s+", " ", re.sub(r"[^\w\s]", " ", q["prompt"].lower())).strip()
        if np in web_prompts_norm:
            errors.append(f"{ctx}: exact prompt matches existing web id={web_prompts_norm[np]}")

    if errors:
        raise SystemExit("VALIDATION FAILED:\n" + "\n".join(errors))

    os.makedirs(os.path.dirname(OUTPUT_PATH), exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(output, f, ensure_ascii=False, indent=2)

    print(f"Saved {len(output)} new MCQ questions (id {output[0]['id']}..{output[-1]['id']}) to {OUTPUT_PATH}")
    print("By Web Chapter:", dict(sorted(Counter(q["chapter"] for q in output).items())))
    print("By Distractor Source:", dict(Counter(q["distractorSource"] for q in output).items()))
    print("Validation: 0 errors")


if __name__ == "__main__":
    main()
