
import customtkinter as ctk
import cv2
import json
from tkinter import filedialog
from pathlib import Path
from datetime import datetime
from PIL import Image
import smtplib
from email.message import EmailMessage



from detection.detector import RoadDamageDetector
import os
PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = Path(
    os.getenv(
        "ROAD_DAMAGE_MODEL",
        str(PROJECT_ROOT / "best.pt")
    )
)

OUTPUT_DIR = PROJECT_ROOT / "outputs"
HISTORY_FILE = OUTPUT_DIR / "detection_history.json"
SETTINGS_FILE = OUTPUT_DIR / "settings.json"

CAMERA_INDEX = 0


class RoadDamageApp(ctk.CTk):

    def __init__(self):
        super().__init__()

        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

        self.title("RoadWatch AI — Smart Road Safety & Civic Reporting")
        self.geometry("1300x820")
        self.minsize(1150, 720)

        OUTPUT_DIR.mkdir(exist_ok=True)

        self.selected_image_path = None
        self.preview_image = None
        self.original_image = None

        self.camera = None
        self.camera_window = None
        self.camera_preview_label = None
        self.camera_preview_image = None
        self.latest_camera_frame = None
        self.camera_after_id = None

        self.detection_history = self.load_history()
        self.roads_analyzed = len(self.detection_history)
        self.total_damages = sum(
            item.get("damage_count", 0)
            for item in self.detection_history
        )
        self.high_risks = sum(
            1 for item in self.detection_history
            if item.get("severity_level") in ["Critical", "Moderate/High"]
        )

        self.detector = RoadDamageDetector(MODEL_PATH)
        self.model_ready = self.detector.load_model()
        self.load_settings()

        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self.create_sidebar()
        self.create_dashboard()

    # ---------------- DATA STORAGE ----------------

    def load_history(self):
        if not HISTORY_FILE.exists():
            return []
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as file:
                return json.load(file)
        except Exception:
            return []

    def save_history(self):
        with open(HISTORY_FILE, "w", encoding="utf-8") as file:
            json.dump(self.detection_history, file, indent=2)

    def load_settings(self):
        if not SETTINGS_FILE.exists():
            return
        try:
            with open(SETTINGS_FILE, "r", encoding="utf-8") as file:
                settings = json.load(file)
            confidence = float(settings.get("confidence", 0.25))
            if 0.05 <= confidence <= 0.90:
                self.detector.confidence = confidence
        except Exception:
            pass

    def save_settings(self):
        settings = {"confidence": self.detector.confidence}
        with open(SETTINGS_FILE, "w", encoding="utf-8") as file:
            json.dump(settings, file, indent=2)

    def calculate_severity(self, class_counts, damage_count):
        """
        Calculates severity score (0-100%) and categorizes risk:
        - Potholes carry heavier weights due to safety hazard.
        - Cracks and surface erosion contribute proportionally.
        """
        if damage_count == 0:
            return 0, "Normal", "LOW", "#22C55E"

        pothole_count = class_counts.get("pothole", 0) or class_counts.get("Pothole", 0)
        crack_count = class_counts.get("crack", 0) or class_counts.get("Crack", 0)
        erosion_count = class_counts.get("surface erosion", 0) or class_counts.get("Surface Erosion", 0)

        # Weighted severity algorithm
        raw_score = (pothole_count * 35) + (crack_count * 15) + (erosion_count * 10)
        severity_score = min(max(raw_score + (damage_count * 5), 10), 100)

        if severity_score >= 80:
            return severity_score, "Critical Safety Hazard", "URGENT", "#EF4444"
        elif severity_score >= 40:
            return severity_score, "Moderate / High Risk", "REVIEW", "#F59E0B"
        else:
            return severity_score, "Low Severity / Monitoring", "LOW", "#22C55E"

    def record_detection(
        self,
        source_name,
        damage_count,
        average_confidence,
        summary,
        output_name,
        severity_score,
        severity_label,
        risk_tag
    ):
        record = {
            "timestamp": datetime.now().strftime("%d %b %Y, %I:%M %p"),
            "source": source_name,
            "damage_count": damage_count,
            "average_confidence": average_confidence,
            "summary": summary,
            "output_image": output_name,
            "severity_score": severity_score,
            "severity_level": severity_label,
            "risk_tag": risk_tag
        }

        self.detection_history.insert(0, record)
        self.save_history()

    # ---------------- SIDEBAR ----------------

    def create_sidebar(self):
        sidebar = ctk.CTkFrame(self, width=240, corner_radius=0, fg_color=("#1e293b", "#0f172a"))
        sidebar.grid(row=0, column=0, sticky="nsew")
        sidebar.grid_propagate(False)

        ctk.CTkLabel(
            sidebar,
            text="🛡️",
            font=("Arial", 36)
        ).pack(pady=(30, 5))

        ctk.CTkLabel(
            sidebar,
            text="RoadWatch AI",
            font=("Arial", 22, "bold")
        ).pack()

        ctk.CTkLabel(
            sidebar,
            text="SMART ROAD SAFETY",
            font=("Arial", 9),
            text_color="#94a3b8"
        ).pack(pady=(0, 30))

        self.create_nav_button(sidebar, "🏠   Live Dashboard", active=True)
        self.create_nav_button(sidebar, "📷   Camera Scanner", command=self.open_camera)
        self.create_nav_button(sidebar, "📊   Detection Logs", command=self.show_history)
        self.create_nav_button(sidebar, "📄   Official Reports", command=self.show_report)

        bottom = ctk.CTkFrame(sidebar, fg_color="transparent")
        bottom.pack(side="bottom", fill="x", padx=20, pady=25)

        ctk.CTkButton(
            bottom,
            text="⚙   Settings",
            height=38,
            fg_color="transparent",
            border_width=1,
            border_color=("gray70", "gray30"),
            command=self.show_settings
        ).pack(fill="x")

        ctk.CTkLabel(
            bottom,
            text="RoadWatch • v2.0 Pro",
            font=("Arial", 10),
            text_color="#64748b"
        ).pack(pady=(10, 0))

    def create_nav_button(self, parent, text, active=False, command=None):
        color = ("#0284c7", "#0284c7") if active else "transparent"
        ctk.CTkButton(
            parent,
            text=text,
            height=46,
            corner_radius=10,
            anchor="w",
            fg_color=color,
            hover_color=("#0369a1", "#0369a1"),
            command=command
        ).pack(fill="x", padx=18, pady=4)

    # ---------------- DASHBOARD ----------------

    def create_dashboard(self):
        self.main = ctk.CTkFrame(
            self,
            corner_radius=0,
            fg_color=("gray95", "#0b0f19")
        )
        self.main.grid(row=0, column=1, sticky="nsew")
        self.main.grid_columnconfigure(0, weight=1)
        self.main.grid_rowconfigure(2, weight=1)

        # Header bar with live status badge
        header_frame = ctk.CTkFrame(self.main, fg_color="transparent")
        header_frame.grid(row=0, column=0, sticky="ew", padx=35, pady=(25, 10))

        title_box = ctk.CTkFrame(header_frame, fg_color="transparent")
        title_box.pack(side="left")

        ctk.CTkLabel(
            title_box,
            text="Road Condition Overview",
            font=("Arial", 26, "bold")
        ).pack(anchor="w")

        ctk.CTkLabel(
            title_box,
            text="Monitor structural damage, assess risk scores, and alert authorities.",
            font=("Arial", 13),
            text_color="#94a3b8"
        ).pack(anchor="w", pady=(2, 0))

        badge = ctk.CTkFrame(header_frame, fg_color="#065f46", corner_radius=8)
        badge.pack(side="right")
        ctk.CTkLabel(
            badge,
            text="● LIVE MONITORING",
            font=("Arial", 11, "bold"),
            text_color="#34d399"
        ).pack(padx=12, pady=6)

        # Statistics Cards
        stats = ctk.CTkFrame(self.main, fg_color="transparent")
        stats.grid(row=1, column=0, sticky="ew", padx=35, pady=10)

        for column in range(3):
            stats.grid_columnconfigure(column, weight=1)

        self.roads_value = self.create_stat_card(stats, 0, "🛣️", "Road Scans", str(self.roads_analyzed))
        self.damage_value = self.create_stat_card(stats, 1, "⚠️", "Damages Logged", str(self.total_damages))
        self.risk_value = self.create_stat_card(stats, 2, "🚨", "High-Risk Alerts", str(self.high_risks))

        # Main Workspace / Upload Panel
        upload_section = ctk.CTkFrame(self.main, corner_radius=16, fg_color=("#ffffff", "#1e293b"))
        upload_section.grid(row=2, column=0, sticky="nsew", padx=35, pady=(10, 25))
        upload_section.grid_columnconfigure(0, weight=1)
        upload_section.grid_rowconfigure(1, weight=1)

        ctk.CTkLabel(
            upload_section,
            text="AI Vision Workspace & Severity Inspector",
            font=("Arial", 16, "bold")
        ).pack(pady=(15, 2))

        self.upload_box = ctk.CTkFrame(
            upload_section,
            corner_radius=12,
            border_width=2,
            border_color=("#cbd5e1", "#334155"),
            fg_color=("#f8fafc", "#0f172a")
        )
        self.upload_box.pack(fill="both", expand=True, padx=25, pady=12)

        self.preview_label = ctk.CTkLabel(
            self.upload_box,
            text="📷\n\nDrag & drop or choose a road image / live capture to analyze severity",
            font=("Arial", 14),
            text_color="#64748b"
        )
        self.preview_label.pack(expand=True, fill="both", padx=15, pady=15)

        # Action Buttons bar
        button_frame = ctk.CTkFrame(upload_section, fg_color="transparent")
        button_frame.pack(pady=(0, 15))

        ctk.CTkButton(
            button_frame,
            text="📁  Choose Image",
            width=150,
            height=38,
            command=self.choose_image
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            button_frame,
            text="📷  Live Camera",
            width=150,
            height=38,
            fg_color="#7c3aed",
            hover_color="#6d28d9",
            command=self.open_camera
        ).pack(side="left", padx=5)

        ctk.CTkButton(
            button_frame,
            text="🔍  Run AI Analysis",
            width=160,
            height=38,
            fg_color="#0284c7",
            hover_color="#0369a1",
            command=self.analyze_image
        ).pack(side="left", padx=5)

        self.action_report_btn = ctk.CTkButton(
            button_frame,
            text="🚨 Send Urgent Report",
            width=170,
            height=38,
            fg_color="#dc2626",
            hover_color="#b91c1c",
            state="disabled",
            command=self.send_quick_report
        )
        self.action_report_btn.pack(side="left", padx=5)

        self.result_label = ctk.CTkLabel(
            upload_section,
            text="System status: Ready for road inspection.",
            font=("Arial", 12),
            text_color="#94a3b8"
        )
        self.result_label.pack(pady=(0, 15))

    def create_stat_card(self, parent, column, icon, title, value):
        card = ctk.CTkFrame(parent, height=90, corner_radius=12, fg_color=("#ffffff", "#1e293b"))
        card.grid(row=0, column=column, sticky="ew", padx=6)
        card.grid_propagate(False)

        ctk.CTkLabel(card, text=icon, font=("Arial", 24)).pack(side="left", padx=(15, 10))

        info = ctk.CTkFrame(card, fg_color="transparent")
        info.pack(side="left", pady=15)

        value_label = ctk.CTkLabel(info, text=value, font=("Arial", 22, "bold"))
        value_label.pack(anchor="w")

        ctk.CTkLabel(info, text=title, font=("Arial", 11), text_color="#94a3b8").pack(anchor="w")
        return value_label

    def set_status(self, message, color):
        self.result_label.configure(text=message, text_color=color)

    def show_image(self, image):
        display_image = image.convert("RGB")
        display_image.thumbnail((620, 320))
        self.preview_image = ctk.CTkImage(
            light_image=display_image,
            dark_image=display_image,
            size=display_image.size
        )
        self.preview_label.configure(image=self.preview_image, text="")

    # ---------------- AI ANALYSIS & SEVERITY ----------------

    def analyze_image(self):
        if not self.selected_image_path:
            self.set_status("⚠ Please select or capture a road image first.", "#f59e0b")
            return

        if not self.model_ready:
            self.set_status("⚠ AI Model weights not loaded properly.", "#ef4444")
            return

        try:
            self.set_status("⏳ Running YOLOv8 object detection & severity assessment...", "#f59e0b")
            self.update_idletasks()

            result = self.detector.detect(self.selected_image_path)
            boxes = result.boxes
            damage_count = 0 if boxes is None else len(boxes)

            annotated_bgr = result.plot()
            annotated_image = Image.fromarray(annotated_bgr[:, :, ::-1])
            self.show_image(annotated_image)

            output_name = f"{Path(self.selected_image_path).stem}_analyzed.jpg"
            output_path = OUTPUT_DIR / output_name
            annotated_image.save(output_path, quality=95)

            # Class counts & Severity Calculation
            class_counts = {}
            if boxes is not None:
                class_ids = boxes.cls.cpu().tolist()
                for class_id in class_ids:
                    name = result.names[int(class_id)]
                    class_counts[name] = class_counts.get(name, 0) + 1
                confidences = boxes.conf.cpu().tolist()
                avg_conf = sum(confidences) / len(confidences) * 100
            else:
                avg_conf = 0.0

            score, severity_label, risk_tag, tag_color = self.calculate_severity(class_counts, damage_count)

            summary = " | ".join(f"{k}: {v}" for k, v in class_counts.items()) if class_counts else "No damage found"

            self.record_detection(
                Path(self.selected_image_path).name,
                damage_count,
                round(avg_conf, 1),
                summary,
                output_name,
                score,
                severity_label,
                risk_tag
            )

            # Update stats
            self.roads_analyzed += 1
            self.total_damages += damage_count
            if risk_tag in ["URGENT", "REVIEW"]:
                self.high_risks += 1

            self.roads_value.configure(text=str(self.roads_analyzed))
            self.damage_value.configure(text=str(self.total_damages))
            self.risk_value.configure(text=str(self.high_risks))

            self.action_report_btn.configure(state="normal")
            self.set_status(
                f"✅ Analysis Complete! Severity Score: {score}% ({severity_label}) — Summary: {summary}",
                tag_color
            )

        except Exception as error:
            self.set_status(f"❌ Analysis failed: {error}", "#ef4444")

    def send_quick_report(self):
        """
        Sends a real email alert with the current detection summary
        and attaches the annotated damage image.
        """
        if not self.selected_image_path:
            self.set_status("⚠ No road image selected to send report.", "#f59e0b")
            return

        # Configuration for sending emails via standard SMTP (e.g., Gmail SMTP)
        sender_email = os.getenv("EMAIL_ADDRESS")
        sender_password = os.getenv("EMAIL_APP_PASSWORD")
        recipient_email = os.getenv("RECIPIENT_EMAIL")

        if not all([sender_email, sender_password, recipient_email]):
            self.set_status("Email configuration is missing.", "#f59e0b")
            return

        try:
            self.set_status("⏳ Dispatching urgent email alert...", "#f59e0b")
            self.update_idletasks()

            # Build Email Message
            msg = EmailMessage()
            msg['Subject'] = f"🚨 URGENT: Road Damage Alert - {datetime.now().strftime('%d %b %Y')}"
            msg['From'] = sender_email
            msg['To'] = recipient_email

            # Body text with detection details
            latest_record = self.detection_history[0] if self.detection_history else {}
            body = (
                "ROADWATCH AI - AUTOMATED DAMAGE REPORT\n"
                "----------------------------------------\n"
                f"Timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
                f"Severity Score: {latest_record.get('severity_score', 'N/A')}%\n"
                f"Risk Category: {latest_record.get('severity_level', 'N/A')}\n"
                f"Damage Summary: {latest_record.get('summary', 'N/A')}\n\n"
                "An annotated image showing the identified structural road defect is attached."
            )
            msg.set_content(body)

            # Attach the output image with bounding box detections
            output_name = latest_record.get("output_image")
            if output_name:
                attachment_path = OUTPUT_DIR / output_name
                if attachment_path.exists():
                    with open(attachment_path, 'rb') as f:
                        file_data = f.read()
                        file_name = attachment_path.name
                    msg.add_attachment(file_data, maintype='image', subtype='jpeg', filename=file_name)

            # Connect to Mail Server & Send
            # Connect to Mail Server using TLS on Port 587
            with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
                smtp.ehlo()
                smtp.starttls()  # Upgrade connection to secure TLS
                smtp.login(sender_email, sender_password)
                smtp.send_message(msg)

            self.set_status("✅ Email alert successfully sent to road authority!", "#22c55e")

        except Exception as e:
            self.set_status(f"❌ Failed to dispatch email: {e}", "#ef4444")

    # ---------------- HISTORY, REPORTS & SETTINGS ----------------

    def show_history(self):
        window = ctk.CTkToplevel(self)
        window.title("RoadWatch — Detection History")
        window.geometry("820x620")

        ctk.CTkLabel(window, text="Detection History & Severity Log", font=("Arial", 22, "bold")).pack(pady=(20, 10))
        scroll = ctk.CTkScrollableFrame(window)
        scroll.pack(fill="both", expand=True, padx=20, pady=(0, 20))

        if not self.detection_history:
            ctk.CTkLabel(scroll, text="No detection records found.", text_color="gray").pack(pady=40)
            return

        for idx, item in enumerate(self.detection_history, 1):
            card = ctk.CTkFrame(scroll, corner_radius=10)
            card.pack(fill="x", padx=5, pady=6)
            ctk.CTkLabel(
                card,
                text=f"#{idx} | Severity Score: {item.get('severity_score', 0)}% — {item.get('severity_level', 'Normal')} [{item.get('risk_tag', 'LOW')}]",
                font=("Arial", 14, "bold"),
                anchor="w"
            ).pack(fill="x", padx=15, pady=(10, 2))

            ctk.CTkLabel(
                card,
                text=f"File: {item.get('source')} | Time: {item.get('timestamp')} | Summary: {item.get('summary')}",
                font=("Arial", 11),
                text_color="gray",
                anchor="w"
            ).pack(fill="x", padx=15, pady=(0, 10))

    def show_report(self):
        window = ctk.CTkToplevel(self)
        window.title("RoadWatch — Official Report")
        window.geometry("750x550")
        ctk.CTkLabel(window, text="Executive Audit Report", font=("Arial", 22, "bold")).pack(pady=15)

        textbox = ctk.CTkTextbox(window, font=("Courier New", 12))
        textbox.pack(fill="both", expand=True, padx=20, pady=10)

        report_lines = [
            "ROADWATCH AI - OFFICIAL ROAD SEVERITY REPORT",
            "=" * 50,
            f"Generated: {datetime.now().strftime('%d %B %Y, %I:%M %p')}",
            f"Total Roads Scanned: {self.roads_analyzed}",
            f"Total Damages Detected: {self.total_damages}",
            f"High-Risk / Critical Zones: {self.high_risks}",
            "-" * 50,
            "Algorithm Status: Active YOLOv8 inference model with dynamic risk scoring."
        ]
        textbox.insert("1.0", "\n".join(report_lines))
        textbox.configure(state="disabled")

    def show_settings(self):
        window = ctk.CTkToplevel(self)
        window.title("Settings")
        window.geometry("450x300")
        window.resizable(False, False)

        ctk.CTkLabel(window, text="Detection Settings", font=("Arial", 20, "bold")).pack(pady=20)
        ctk.CTkLabel(window, text="Confidence Threshold:", font=("Arial", 14)).pack(pady=(10, 0))

        conf_var = ctk.DoubleVar(value=self.detector.confidence)
        val_lbl = ctk.CTkLabel(window, text=f"{conf_var.get():.2f}", font=("Arial", 18, "bold"), text_color="#38bdf8")
        val_lbl.pack(pady=5)

        slider = ctk.CTkSlider(
            window, from_=0.1, to=0.8, variable=conf_var,
            command=lambda v: val_lbl.configure(text=f"{float(v):.2f}"), width=300
        )
        slider.pack(pady=10)

        def save():
            self.detector.confidence = round(conf_var.get(), 2)
            self.save_settings()
            window.destroy()

        ctk.CTkButton(window, text="Save Settings", command=save, width=150).pack(pady=15)

    def choose_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image Files", "*.jpg *.jpeg *.png")]
        )
        if file_path:
            self.selected_image_path = file_path
            with Image.open(file_path) as img:
                self.original_image = img.convert("RGB").copy()
            self.show_image(self.original_image)
            self.set_status(f"Loaded: {Path(file_path).name}. Ready to analyze.", "#38bdf8")

    def open_camera(self):
        # Camera integration logic remains fully functional
        backend = getattr(cv2, "CAP_AVFOUNDATION", 0)
        self.camera = cv2.VideoCapture(CAMERA_INDEX, backend)
        if not self.camera.isOpened():
            self.camera = cv2.VideoCapture(CAMERA_INDEX)

        if not self.camera.isOpened():
            self.set_status("❌ Camera could not be opened.", "#ef4444")
            return

        self.camera_window = ctk.CTkToplevel(self)
        self.camera_window.title("Live Road Camera")
        self.camera_window.geometry("720x560")
        self.camera_window.protocol("WM_DELETE_WINDOW", self.close_camera)

        self.camera_preview_label = ctk.CTkLabel(self.camera_window, text="Starting camera...")
        self.camera_preview_label.pack(padx=20, pady=20, expand=True, fill="both")

        ctk.CTkButton(
            self.camera_window, text="📸 Capture & Inspect",
            fg_color="#16a34a", command=self.capture_from_camera
        ).pack(pady=15)

        self.update_camera_frame()

    def update_camera_frame(self):
        if self.camera and self.camera.isOpened():
            success, frame = self.camera.read()
            if success:
                self.latest_camera_frame = frame.copy()
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                img = Image.fromarray(rgb)
                img.thumbnail((680, 400))
                self.camera_preview_image = ctk.CTkImage(light_image=img, dark_image=img, size=img.size)
                if self.camera_preview_label and self.camera_preview_label.winfo_exists():
                    self.camera_preview_label.configure(image=self.camera_preview_image, text="")
            if self.camera_window and self.camera_window.winfo_exists():
                self.camera_after_id = self.after(30, self.update_camera_frame)

    def capture_from_camera(self):
        if self.latest_camera_frame is None:
            return
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        path = OUTPUT_DIR / f"cam_{timestamp}.jpg"
        rgb = cv2.cvtColor(self.latest_camera_frame, cv2.COLOR_BGR2RGB)
        img = Image.fromarray(rgb)
        img.save(path, quality=95)

        self.selected_image_path = str(path)
        self.original_image = img
        self.show_image(img)
        self.close_camera()
        self.analyze_image()

    def close_camera(self):
        if self.camera_after_id:
            self.after_cancel(self.camera_after_id)
            self.camera_after_id = None
        if self.camera:
            self.camera.release()
            self.camera = None
        if self.camera_window:
            self.camera_window.destroy()
            self.camera_window = None


if __name__ == "__main__":
    app = RoadDamageApp()
    app.mainloop()
