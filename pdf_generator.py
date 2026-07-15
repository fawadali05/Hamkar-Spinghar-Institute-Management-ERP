import io
import os
import qrcode
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4, landscape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, KeepTogether, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.graphics.barcode import code128

# High-Grade Corporate Design Colors (Geometric Accent Style)
PRIMARY_COLOR = colors.HexColor('#0b1426')     # Deep Luxury Navy Blue
ACCENT_BLUE = colors.HexColor('#2563eb')       # Premium Royal Blue
SECONDARY_COLOR = colors.HexColor('#ea580c')   # Accented Orange
TEXT_DARK = colors.HexColor('#1f2937')
BORDER_COLOR = colors.HexColor('#cbd5e1')
BG_LIGHT = colors.HexColor('#f8fafc')

def get_qr_image(data, size=80):
    """Generates an in-memory QR code image."""
    qr = qrcode.QRCode(version=1, box_size=10, border=1)
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")
    buf = io.BytesIO()
    img.save(buf, format='PNG')
    buf.seek(0)
    return Image(buf, width=size, height=size)

def get_barcode_flowable(data, width=0.7, height=12):
    """Generates a ReportLab barcode flowable."""
    try:
        return code128.Code128(data, barHeight=height, barWidth=width)
    except Exception:
        styles = getSampleStyleSheet()
        return Paragraph(f"<b>{data}</b>", styles['Normal'])

def generate_student_card(student, setting):
    """Generates a professional double-sided vertical ID Card matching the geometric slanted banner design."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()
    
    # Custom Card Typography Styles (Clean & Centered)
    title_style = ParagraphStyle('CTitle', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, textColor=colors.white, alignment=1)
    subtitle_style = ParagraphStyle('CSub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=5.5, textColor=colors.HexColor('#93c5fd'), alignment=1, letterSpacing=0.5)
    name_style = ParagraphStyle('CName', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=12, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=1)
    role_style = ParagraphStyle('CRole', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=6.5, textColor=SECONDARY_COLOR, alignment=1, letterSpacing=1, spaceAfter=8)
    label_style = ParagraphStyle('CLabel', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=6.5, textColor=PRIMARY_COLOR)
    val_style = ParagraphStyle('CVal', parent=styles['Normal'], fontName='Helvetica', fontSize=6.5, textColor=TEXT_DARK)
    back_text = ParagraphStyle('CBText', parent=styles['Normal'], fontName='Helvetica', fontSize=5.5, textColor=TEXT_DARK, leading=7.5)

    # ------------------ FRONT SIDE DESIGN ------------------
    # Slanted Blue / Navy Header
    front_header = Table([
        [Paragraph(setting.institute_name.upper(), title_style)],
        [Paragraph("STUDENT IDENTIFICATION BADGE", subtitle_style)]
    ], colWidths=[220])
    front_header.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PRIMARY_COLOR),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('LINEBELOW', (0,0), (-1,-1), 1.5, ACCENT_BLUE), # Slanted accent separator line
    ]))

    # Centered Student Photo
    photo_path = os.path.join("static", "uploads", "students", student.photo)
    if os.path.exists(photo_path) and os.path.isfile(photo_path):
        try:
            photo_flowable = Image(photo_path, width=58, height=58)
        except Exception:
            photo_flowable = Paragraph("<b>[ NO PHOTO ]</b>", val_style)
    else:
        photo_flowable = Paragraph("<b>[ NO PHOTO ]</b>", val_style)

    photo_table = Table([[photo_flowable]], colWidths=[64])
    photo_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))

    # Details table (Left-aligned key, Right-aligned value)
    details_data = [
        [Paragraph("ID No :", label_style), Paragraph(student.student_id_str, val_style)],
        [Paragraph("Course :", label_style), Paragraph(student.course.name if student.course else 'N/A', val_style)],
        [Paragraph("Batch :", label_style), Paragraph(student.batch.name if student.batch else 'N/A', val_style)],
        [Paragraph("Roll No :", label_style), Paragraph(student.roll_number or 'N/A', val_style)],
        [Paragraph("Contact :", label_style), Paragraph(student.phone, val_style)]
    ]
    details_table = Table(details_data, colWidths=[50, 140])
    details_table.setStyle(TableStyle([
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('TOPPADDING', (0,0), (-1,-1), 1.5),
        ('ALIGN', (0,0), (-1,-1), 'LEFT'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEBELOW', (0,0), (-1,-1), 0.25, colors.HexColor('#f1f5f9')),
    ]))

    # Slanted Accent Bottom Banner
    front_footer = Table([[""]], colWidths=[220], rowHeights=[10])
    front_footer.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PRIMARY_COLOR),
        ('LINEABOVE', (0,0), (-1,-1), 2, ACCENT_BLUE),
    ]))

    front_elements = [
        front_header,
        Spacer(1, 10),
        photo_table,
        Spacer(1, 4),
        Paragraph(student.name.upper(), name_style),
        Paragraph("VOCATIONAL STUDENT", role_style),
        details_table,
        Spacer(1, 10),
        front_footer
    ]
    
    front_card = Table([[front_elements]], colWidths=[220])
    front_card.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1.5, PRIMARY_COLOR),
        ('BACKGROUND', (0,0), (-1,-1), colors.white),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))

    # ------------------ BACK SIDE DESIGN ------------------
    back_header = Table([
        [Paragraph("OFFICIAL INSTRUCTIONS", ParagraphStyle('BHead', parent=title_style, fontSize=7.5))]
    ], colWidths=[220])
    back_header.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#111827')),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))

    instr_text = """
    1. This identification card is property of the center.<br/>
    2. Student must wear this badge inside classes & practical labs.<br/>
    3. Any loss must be reported to the registrar immediately.<br/>
    4. For verification scan the QR code using any smartphone camera.
    """
    instr_para = Paragraph(instr_text, back_text)

    # QR and Barcode Verification Panel
    qr_verify = get_qr_image(f"VERIFY:{student.student_id_str}", size=50)
    barcode_flow = get_barcode_flowable(student.student_id_str, width=0.7, height=12)
    
    back_details = [
        [qr_verify],
        [barcode_flow],
        [Paragraph(student.student_id_str, val_style)]
    ]
    back_details_table = Table(back_details, colWidths=[200])
    back_details_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 1),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
    ]))

    back_footer = Table([
        [Paragraph("____________________________<br/><b>DIRECTOR SIGNATURE</b>", ParagraphStyle('BSig', parent=back_text, alignment=1, fontSize=5.5))]
    ], colWidths=[220])
    back_footer.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ]))

    back_elements = [
        back_header,
        Spacer(1, 10),
        instr_para,
        Spacer(1, 10),
        back_details_table,
        Spacer(1, 20),
        back_footer
    ]
    
    back_card = Table([[back_elements]], colWidths=[220])
    back_card.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1.5, PRIMARY_COLOR),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#fffdfa')),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))

    # Combine Both Sides Side-by-Side (Ready to fold!)
    double_card = Table([[front_card, Spacer(1, 1), back_card]], colWidths=[220, 20, 220])
    double_card.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))

    story.append(Spacer(1, 40))
    story.append(Paragraph(f"<font color='#0b1426'><b>{setting.institute_name.upper()}</b></font>", ParagraphStyle('OrgN', parent=styles['Normal'], alignment=1, fontSize=11, spaceAfter=20)))
    story.append(double_card)
    story.append(Spacer(1, 40))
    story.append(Paragraph("<b>Print & Fold Instruction:</b> Print this layout on high-resolution photo card stock, cut out both sides together, and fold in the middle to fit standard PVC badge holders.", ParagraphStyle('PInstr', parent=styles['Normal'], alignment=1, fontSize=8, textColor=colors.gray)))
    
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_staff_card(staff, setting):
    """Generates a professional double-sided vertical Faculty/Instructor ID Card matching the geometric slanted banner."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=30, leftMargin=30, topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle('CTitleS', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, textColor=colors.white, alignment=1)
    subtitle_style = ParagraphStyle('CSubS', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=5.5, textColor=colors.HexColor('#ffedd5'), alignment=1, letterSpacing=0.5)
    name_style = ParagraphStyle('CNameS', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=12, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=1)
    role_style = ParagraphStyle('CRoleS', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=6.5, textColor=ACCENT_BLUE, alignment=1, letterSpacing=1, spaceAfter=8)
    label_style = ParagraphStyle('CLabelS', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=6.5, textColor=PRIMARY_COLOR)
    val_style = ParagraphStyle('CValS', parent=styles['Normal'], fontName='Helvetica', fontSize=6.5, textColor=TEXT_DARK)
    back_text = ParagraphStyle('CBTextS', parent=styles['Normal'], fontName='Helvetica', fontSize=5.5, textColor=TEXT_DARK, leading=7.5)

    # FRONT
    front_header = Table([
        [Paragraph(setting.institute_name.upper(), title_style)],
        [Paragraph("OFFICIAL EMPLOYEE PASS BADGE", subtitle_style)]
    ], colWidths=[220])
    front_header.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PRIMARY_COLOR),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 6),
        ('LINEBELOW', (0,0), (-1,-1), 1.5, SECONDARY_COLOR), # Accent orange banner line for staff
    ]))

    photo_path = os.path.join("static", "uploads", "staff", staff.photo)
    if os.path.exists(photo_path) and os.path.isfile(photo_path):
        try:
            photo_flowable = Image(photo_path, width=58, height=58)
        except Exception:
            photo_flowable = Paragraph("<b>[ NO PHOTO ]</b>", val_style)
    else:
        photo_flowable = Paragraph("<b>[ NO PHOTO ]</b>", val_style)

    photo_table = Table([[photo_flowable]], colWidths=[64])
    photo_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('TOPPADDING', (0,0), (-1,-1), 2),
        ('BOTTOMPADDING', (0,0), (-1,-1), 2),
    ]))

    details_data = [
        [Paragraph("Employee ID :", label_style), Paragraph(staff.employee_id_str, val_style)],
        [Paragraph("Designation :", label_style), Paragraph(staff.designation, val_style)],
        [Paragraph("Department :", label_style), Paragraph(staff.department.name if staff.department else 'General', val_style)],
        [Paragraph("Phone No :", label_style), Paragraph(staff.phone, val_style)],
        [Paragraph("Joining Date :", label_style), Paragraph(str(staff.joining_date), val_style)]
    ]
    details_table = Table(details_data, colWidths=[55, 135])
    details_table.setStyle(TableStyle([
        ('BOTTOMPADDING', (0,0), (-1,-1), 1.5),
        ('TOPPADDING', (0,0), (-1,-1), 1.5),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('LINEBELOW', (0,0), (-1,-1), 0.25, colors.HexColor('#f1f5f9')),
    ]))

    front_footer = Table([[""]], colWidths=[220], rowHeights=[10])
    front_footer.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), PRIMARY_COLOR),
        ('LINEABOVE', (0,0), (-1,-1), 2, SECONDARY_COLOR),
    ]))

    front_elements = [
        front_header,
        Spacer(1, 10),
        photo_table,
        Spacer(1, 4),
        Paragraph(staff.full_name.upper(), name_style),
        Paragraph(staff.designation.upper(), role_style),
        details_table,
        Spacer(1, 10),
        front_footer
    ]
    
    front_card = Table([[front_elements]], colWidths=[220])
    front_card.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1.5, PRIMARY_COLOR),
        ('BACKGROUND', (0,0), (-1,-1), colors.white),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))

    # BACK
    back_header = Table([
        [Paragraph("OFFICIAL EMPLOYEE INSTRUCTIONS", ParagraphStyle('BHeadS', parent=title_style, fontSize=7.5))]
    ], colWidths=[220])
    back_header.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#111827')),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 4),
        ('TOPPADDING', (0,0), (-1,-1), 4),
    ]))

    instr_text = """
    1. This ID card is strictly non-transferable and remains property of the center.<br/>
    2. Employee must keep this badge visible while inside classes & practical labs.<br/>
    3. Any loss must be reported to the administration center office counter.<br/>
    4. For verification scan the QR code using any smartphone camera.
    """
    instr_para = Paragraph(instr_text, back_text)

    qr_verify = get_qr_image(f"VERIFY:{staff.employee_id_str}", size=50)
    barcode_flow = get_barcode_flowable(staff.employee_id_str, width=0.7, height=12)
    
    back_details = [
        [qr_verify],
        [barcode_flow],
        [Paragraph(staff.employee_id_str, val_style)]
    ]
    back_details_table = Table(back_details, colWidths=[200])
    back_details_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('TOPPADDING', (0,0), (-1,-1), 1),
        ('BOTTOMPADDING', (0,0), (-1,-1), 1),
    ]))

    back_footer = Table([
        [Paragraph("____________________________<br/><b>ISSUING AUTHORITY</b>", ParagraphStyle('BSigS', parent=back_text, alignment=1, fontSize=5.5))]
    ], colWidths=[220])
    back_footer.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ]))

    back_elements = [
        back_header,
        Spacer(1, 10),
        instr_para,
        Spacer(1, 10),
        back_details_table,
        Spacer(1, 20),
        back_footer
    ]
    
    back_card = Table([[back_elements]], colWidths=[220])
    back_card.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1.5, SECONDARY_COLOR),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#fffdfa')),
        ('TOPPADDING', (0,0), (-1,-1), 0),
        ('BOTTOMPADDING', (0,0), (-1,-1), 0),
        ('LEFTPADDING', (0,0), (-1,-1), 0),
        ('RIGHTPADDING', (0,0), (-1,-1), 0),
    ]))

    double_card = Table([[front_card, Spacer(1, 1), back_card]], colWidths=[220, 20, 220])
    double_card.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))

    story.append(Spacer(1, 40))
    story.append(Paragraph(f"<font color='#ea580c'><b>{setting.institute_name.upper()}</b></font>", ParagraphStyle('OrgNS', parent=styles['Normal'], alignment=1, fontSize=11, spaceAfter=20)))
    story.append(double_card)
    story.append(Spacer(1, 40))
    story.append(Paragraph("<b>Print & Fold Instruction:</b> Print this layout on high-resolution photo card stock, cut out both sides together, and fold in the middle to fit standard PVC badge holders.", ParagraphStyle('PInstrS', parent=styles['Normal'], alignment=1, fontSize=8, textColor=colors.gray)))
    
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_certificate(student, course, cert_num, date_issued, setting):
    """Generates an elite landscape certificate of completion matching premium academic standards."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4), rightMargin=30, leftMargin=30, topMargin=30, bottomMargin=30)
    story = []
    styles = getSampleStyleSheet()

    # Academic Calligraphy Styles
    inst_title = ParagraphStyle('C_Inst', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=22, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=2)
    inst_sub = ParagraphStyle('C_Sub', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, textColor=SECONDARY_COLOR, alignment=1, spaceAfter=25, letterSpacing=2)
    cert_title = ParagraphStyle('C_Title', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=24, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=15, letterSpacing=1)
    cert_desc = ParagraphStyle('C_Desc', parent=styles['Normal'], fontName='Times-Roman', fontSize=13, textColor=TEXT_DARK, alignment=1, leading=18, spaceAfter=12)
    name_style = ParagraphStyle('C_Name', parent=styles['Normal'], fontName='Times-Bold', fontSize=26, textColor=SECONDARY_COLOR, alignment=1, spaceAfter=12)
    footer_text = ParagraphStyle('C_Foot', parent=styles['Normal'], fontName='Helvetica', fontSize=8, textColor=colors.gray, alignment=1)

    elements = []
    elements.append(Spacer(1, 15))
    elements.append(Paragraph(setting.institute_name.upper(), inst_title))
    elements.append(Paragraph("TECHNICAL & VOCATIONAL TRAINING CENTER", inst_sub))
    elements.append(Paragraph("<b>CERTIFICATE OF COMPLETION</b>", cert_title))
    elements.append(Paragraph("This academic award is proudly presented to", ParagraphStyle('Pres', parent=styles['Normal'], fontName='Times-Italic', fontSize=12, alignment=1, spaceAfter=12)))
    elements.append(Paragraph(student.name.upper(), name_style))
    elements.append(Paragraph(f"for successfully completing the technical curriculum and training program in", cert_desc))
    elements.append(Paragraph(f"<b>{course.name.upper()}</b>", ParagraphStyle('C_CName', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=16, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=12)))
    elements.append(Paragraph(f"and having passed the examinations and practical lab validations with academic honors. Duration: {course.duration_months} Months ({course.theory_hours}h Theory / {course.practical_hours}h Practicals).", cert_desc))
    elements.append(Spacer(1, 10))

    # Signatures & Verification Grid
    qr_verify = get_qr_image(f"VERIFY-CERT:{cert_num}", size=55)
    barcode_flow = get_barcode_flowable(cert_num, width=0.7, height=18)
    
    qr_box = Table([[qr_verify], [barcode_flow], [Paragraph(cert_num, footer_text)]], colWidths=[150])
    qr_box.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
    ]))

    sig_line = Paragraph("___________________________<br/><b>Director / Principal</b>", ParagraphStyle('Sig', parent=footer_text, alignment=1))
    instructor_line = Paragraph("___________________________<br/><b>Course Instructor</b>", ParagraphStyle('InsSig', parent=footer_text, alignment=1))

    footer_grid = Table([[qr_box, instructor_line, sig_line]], colWidths=[180, 270, 270])
    footer_grid.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'BOTTOM'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ]))
    
    elements.append(footer_grid)

    inner_container = Table([[elements]], colWidths=[740], rowHeights=[480])
    inner_container.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 2.5, PRIMARY_COLOR),          # Deep Navy outer boundary
        ('INNERGRID', (0,0), (-1,-1), 1, SECONDARY_COLOR),    # Gold inner hairline border
        ('PADDING', (0,0), (-1,-1), 15),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#fffdf8')), # Cream texture
    ]))
    
    story.append(inner_container)
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_fee_card(student, payments, setting):
    """Generates an academic student Monthly Clearance Fee Card detailing payments."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()

    title_style = ParagraphStyle('T_Head', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=15, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=3)
    meta_label = ParagraphStyle('T_MetaL', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8.5, textColor=PRIMARY_COLOR)
    meta_val = ParagraphStyle('T_MetaV', parent=styles['Normal'], fontName='Helvetica', fontSize=8.5, textColor=TEXT_DARK)
    h_style = ParagraphStyle('T_Col', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, textColor=colors.white, alignment=1)
    c_style = ParagraphStyle('T_Cell', parent=styles['Normal'], fontName='Helvetica', fontSize=8, textColor=TEXT_DARK, alignment=1)

    story.append(Paragraph(setting.institute_name.upper(), ParagraphStyle('T_Inst', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=18, textColor=PRIMARY_COLOR, alignment=1, spaceAfter=2)))
    story.append(Paragraph("OFFICIAL STUDENT FEE & CLEARANCE CARD CARD", title_style))
    story.append(Spacer(1, 10))

    meta_data = [
        [Paragraph("STUDENT ID:", meta_label), Paragraph(student.student_id_str, meta_val), Paragraph("FATHER'S NAME:", meta_label), Paragraph(student.father_name, meta_val)],
        [Paragraph("STUDENT NAME:", meta_label), Paragraph(student.name, meta_val), Paragraph("PROGRAM COURSE:", meta_label), Paragraph(student.course.name if student.course else 'N/A', meta_val)],
        [Paragraph("ASSIGNED BATCH:", meta_label), Paragraph(student.batch.name if student.batch else 'N/A', meta_val), Paragraph("SESSION YEAR:", meta_label), Paragraph(setting.session_year, meta_val)],
    ]
    meta_table = Table(meta_data, colWidths=[100, 160, 100, 160])
    meta_table.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1, BORDER_COLOR),
        ('BACKGROUND', (0,0), (-1,-1), BG_LIGHT),
        ('PADDING', (0,0), (-1,-1), 6),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 20))

    headers = [
        Paragraph("Receipt No", h_style),
        Paragraph("Paid Date", h_style),
        Paragraph("Payment Item Description", h_style),
        Paragraph("Paid Amount", h_style),
        Paragraph("Dues Remaining", h_style),
        Paragraph("Status", h_style)
    ]
    table_data = [headers]

    for p in payments:
        desc_text = f"Admission/Tuition Fee payment via {p.payment_mode}"
        table_data.append([
            Paragraph(p.receipt_no, c_style),
            Paragraph(str(p.date_paid), c_style),
            Paragraph(desc_text, c_style),
            Paragraph(f"{p.total_paid:,.0f} {setting.currency}", c_style),
            Paragraph(f"{p.remaining_due:,.0f} {setting.currency}", c_style),
            Paragraph("PAID" if p.remaining_due <= 0 else "PARTIAL", ParagraphStyle('St', parent=c_style, fontName='Helvetica-Bold', textColor=colors.HexColor('#16a34a') if p.remaining_due <=0 else colors.HexColor('#dc2626')))
        ])

    ledger_table = Table(table_data, colWidths=[80, 70, 180, 80, 70, 40])
    ledger_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('GRID', (0,0), (-1,-1), 0.5, BORDER_COLOR),
        ('PADDING', (0,0), (-1,-1), 6),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, BG_LIGHT]),
    ]))
    story.append(ledger_table)

    story.append(Spacer(1, 40))
    sig_data = [
        [Paragraph("___________________________<br/><b>Authorized Student Signature</b>", meta_val), Paragraph("___________________________<br/><b>Office Accountant Seal & Signature</b>", meta_val)]
    ]
    sig_table = Table(sig_data, colWidths=[260, 260])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
    ]))
    story.append(sig_table)

    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_fee_receipt(payment, student, setting):
    """Generates a professional financial Fee Receipt with duplicate Student & Office Copy on single A4."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=36, bottomMargin=36)
    story = []
    styles = getSampleStyleSheet()
    
    inst_style = ParagraphStyle('R_Inst', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=14, textColor=PRIMARY_COLOR, spaceAfter=2)
    meta_style = ParagraphStyle('R_Meta', parent=styles['Normal'], fontName='Helvetica', fontSize=8, textColor=TEXT_DARK)
    header_style = ParagraphStyle('R_Head', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, textColor=colors.white, alignment=1)
    cell_style = ParagraphStyle('R_Cell', parent=styles['Normal'], fontName='Helvetica', fontSize=9, textColor=TEXT_DARK)
    cell_bold = ParagraphStyle('R_CellB', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=9, textColor=TEXT_DARK)

    def build_receipt_section(copy_name):
        elements = []
        qr_code = get_qr_image(f"RECEIPT:{payment.receipt_no}", size=50)
        
        inst_info = [
            [Paragraph(setting.institute_name.upper(), inst_style), qr_code],
            [Paragraph(f"Address: {setting.address}<br/>Phone: {setting.phone} | Email: {setting.email}", meta_style), ""]
        ]
        inst_table = Table(inst_info, colWidths=[400, 120])
        inst_table.setStyle(TableStyle([
            ('VALIGN', (0,0), (-1,-1), 'TOP'),
            ('SPAN', (0,1), (1,1)),
            ('BOTTOMPADDING', (0,0), (-1,-1), 2),
        ]))
        
        elements.append(inst_table)
        elements.append(Spacer(1, 10))
        
        rec_details = [
            [Paragraph(f"<b>Receipt No:</b> {payment.receipt_no}", meta_style), Paragraph(f"<b>Date Paid:</b> {payment.date_paid}", meta_style)],
            [Paragraph(f"<b>Student ID:</b> {student.student_id_str}", meta_style), Paragraph(f"<b>Student Name:</b> {student.name}", meta_style)],
            [Paragraph(f"<b>Course:</b> {payment.course.name if payment.course else 'N/A'}", meta_style), Paragraph(f"<b>Payment Mode:</b> {payment.payment_mode}", meta_style)],
            [Paragraph(f"<b>Copy Type:</b> <font color='orange'><b>{copy_name}</b></font>", meta_style), Paragraph(f"<b>Cashier:</b> {payment.created_by or 'Admin'}", meta_style)]
        ]
        rec_table = Table(rec_details, colWidths=[260, 260])
        rec_table.setStyle(TableStyle([
            ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#e5e7eb')),
            ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f9fafb')),
            ('PADDING', (0,0), (-1,-1), 4),
        ]))
        elements.append(rec_table)
        elements.append(Spacer(1, 10))
        
        fees_headers = [Paragraph("Fee Description", header_style), Paragraph("Amount Paid", header_style)]
        fees_data = [fees_headers]
        
        fee_items = [
            ("Admission Fee", payment.admission_fee_paid),
            ("Monthly Fee", payment.monthly_fee_paid),
            ("Lab Fee", payment.lab_fee_paid),
            ("Exam Fee", payment.exam_fee_paid),
            ("Certificate Fee", payment.certificate_fee_paid),
            ("Library Fee", payment.library_fee_paid),
            ("Registration Fee", payment.registration_fee_paid),
            ("Other Charges", payment.other_charges_paid),
            ("Scholarship Applied", -payment.scholarship_applied),
            ("Discount Applied", -payment.discount_applied),
            ("Fine Applied", payment.fine_applied),
        ]
        
        for name, val in fee_items:
            if val != 0.0:
                val_str = f"{val:,.2f} {setting.currency}"
                if val < 0:
                    val_str = f"({abs(val):,.2f}) {setting.currency}"
                fees_data.append([Paragraph(name, cell_style), Paragraph(val_str, cell_style)])
                
        fees_data.append([Paragraph("<b>Total Paid Amount</b>", cell_bold), Paragraph(f"<b>{payment.total_paid:,.2f} {setting.currency}</b>", cell_bold)])
        fees_data.append([Paragraph("Remaining Balance Due", cell_style), Paragraph(f"{payment.remaining_due:,.2f} {setting.currency}", cell_style)])
        
        fees_table = Table(fees_data, colWidths=[360, 160])
        fees_table.setStyle(TableStyle([
            ('BACKGROUND', (0,0), (1,0), PRIMARY_COLOR),
            ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#d1d5db')),
            ('ALIGN', (1,0), (1,-1), 'RIGHT'),
            ('PADDING', (0,0), (-1,-1), 4),
            ('BACKGROUND', (0,-2), (1,-2), colors.HexColor('#ffedd5')),
        ]))
        elements.append(fees_table)
        elements.append(Spacer(1, 15))
        
        sig_data = [
            [Paragraph("___________________________<br/><b>Student Signature</b>", meta_style), Paragraph("___________________________<br/><b>Accountant Stamp & Sign</b>", meta_style)]
        ]
        sig_table = Table(sig_data, colWidths=[260, 260])
        sig_table.setStyle(TableStyle([
            ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ]))
        elements.append(sig_table)
        
        return KeepTogether(elements)

    story.append(build_receipt_section("STUDENT COPY"))
    story.append(Spacer(1, 20))
    line_data = [["- - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - - -"]]
    line_table = Table(line_data, colWidths=[520])
    line_table.setStyle(TableStyle([
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(line_table)
    story.append(build_receipt_section("OFFICE COPY"))
    
    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_repair_invoice(repair, setting):
    """Generates a professional mobile repair department invoice."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=40, leftMargin=40, topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()
    
    inst_style = ParagraphStyle('Inv_Inst', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=16, textColor=PRIMARY_COLOR, spaceAfter=2)
    title_style = ParagraphStyle('Inv_Title', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=14, textColor=SECONDARY_COLOR, alignment=2)
    meta_style = ParagraphStyle('Inv_Meta', parent=styles['Normal'], fontName='Helvetica', fontSize=9, textColor=TEXT_DARK)
    header_style = ParagraphStyle('Inv_Head', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, textColor=colors.white, alignment=0)
    cell_style = ParagraphStyle('Inv_Cell', parent=styles['Normal'], fontName='Helvetica', fontSize=9, textColor=TEXT_DARK)
    cell_bold = ParagraphStyle('Inv_CellB', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=10, textColor=TEXT_DARK)

    logo_qr = get_qr_image(f"REPAIR:{repair.repair_no}", size=60)
    header_data = [
        [Paragraph(setting.institute_name.upper(), inst_style), Paragraph("REPAIR INVOICE", title_style)],
        [Paragraph(f"Address: {setting.address}<br/>Phone: {setting.phone}<br/>Email: {setting.email}", meta_style), logo_qr]
    ]
    header_table = Table(header_data, colWidths=[380, 140])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 10))

    details = [
        [Paragraph(f"<b>Invoice No:</b> {repair.repair_no}", meta_style), Paragraph(f"<b>Customer Name:</b> {repair.customer_name}", meta_style)],
        [Paragraph(f"<b>Phone Number:</b> {repair.phone}", meta_style), Paragraph(f"<b>Repair Status:</b> <font color='orange'><b>{repair.status}</b></font>", meta_style)],
        [Paragraph(f"<b>Device Model:</b> {repair.brand} {repair.model}", meta_style), Paragraph(f"<b>IMEI:</b> {repair.imei or 'N/A'}", meta_style)],
        [Paragraph(f"<b>Accessories Recv:</b> {repair.accessories or 'None'}", meta_style), Paragraph(f"<b>Delivery Date:</b> {repair.delivery_date or 'N/A'}", meta_style)],
    ]
    details_table = Table(details, colWidths=[260, 260])
    details_table.setStyle(TableStyle([
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#e5e7eb')),
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f9fafb')),
        ('PADDING', (0,0), (-1,-1), 6),
    ]))
    story.append(details_table)
    story.append(Spacer(1, 15))

    prob_data = [
        [Paragraph("Problem Description", header_style)],
        [Paragraph(repair.problem, cell_style)]
    ]
    prob_table = Table(prob_data, colWidths=[520])
    prob_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('GRID', (0,0), (-1,-1), 1, colors.HexColor('#d1d5db')),
        ('PADDING', (0,0), (-1,-1), 8),
    ]))
    story.append(prob_table)
    story.append(Spacer(1, 15))

    charges_headers = [Paragraph("Item / Service Description", header_style), Paragraph("Cost", header_style)]
    charges_data = [charges_headers]
    
    if repair.parts_used:
        charges_data.append([Paragraph(f"Parts Used: {repair.parts_used}", cell_style), Paragraph("-", cell_style)])
    
    charges_data.append([Paragraph("Estimated Cost", cell_style), Paragraph(f"{repair.estimated_cost:,.2f} {setting.currency}", cell_style)])
    charges_data.append([Paragraph("<b>Final / Total Cost</b>", cell_bold), Paragraph(f"<b>{repair.final_cost:,.2f} {setting.currency}</b>", cell_bold)])
    
    charges_table = Table(charges_data, colWidths=[380, 140])
    charges_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (1,0), PRIMARY_COLOR),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#d1d5db')),
        ('ALIGN', (1,1), (1,-1), 'RIGHT'),
        ('PADDING', (0,0), (-1,-1), 6),
        ('BACKGROUND', (0,-1), (1,-1), colors.HexColor('#ffedd5')),
    ]))
    story.append(charges_table)
    story.append(Spacer(1, 25))

    terms = """
    <b>Terms & Conditions:</b><br/>
    1. Warranty on repairs: %s Months (if applicable).<br/>
    2. Physical damage, liquid exposure, or third-party tampering voids all warranties.<br/>
    3. Items left over 30 days are subject to disposal or sale to recover repair costs.
    """ % (repair.warranty_months or 0)
    
    terms_para = Paragraph(terms, ParagraphStyle('Inv_Terms', parent=styles['Normal'], fontSize=8, leading=10, textColor=colors.gray))
    
    sig_data = [
        [terms_para, Paragraph("___________________________<br/><b>Customer Signature</b>", meta_style), Paragraph("___________________________<br/><b>Technician / Agent</b>", meta_style)]
    ]
    sig_table = Table(sig_data, colWidths=[240, 140, 140])
    sig_table.setStyle(TableStyle([
        ('ALIGN', (1,0), (-1,-1), 'CENTER'),
        ('VALIGN', (0,0), (-1,-1), 'BOTTOM'),
        ('PADDING', (0,0), (-1,-1), 4),
    ]))
    story.append(sig_table)

    doc.build(story)
    buffer.seek(0)
    return buffer


def generate_report_pdf(title, headers, data, setting):
    """Generates clean tabular grids for system-wide printable PDF reports with premium corporate look."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4, rightMargin=36, leftMargin=36, topMargin=40, bottomMargin=40)
    story = []
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'RepTitle',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=16,
        textColor=PRIMARY_COLOR,
        alignment=1,
        spaceAfter=5
    )
    subtitle_style = ParagraphStyle(
        'RepSub',
        parent=styles['Normal'],
        fontName='Helvetica-Bold',
        fontSize=12,
        textColor=SECONDARY_COLOR,
        alignment=1,
        spaceAfter=15
    )
    meta_style = ParagraphStyle('RepMeta', parent=styles['Normal'], fontName='Helvetica', fontSize=8, textColor=colors.gray)
    h_style = ParagraphStyle('RepColHead', parent=styles['Normal'], fontName='Helvetica-Bold', fontSize=8, textColor=colors.white, alignment=0)
    c_style = ParagraphStyle('RepCell', parent=styles['Normal'], fontName='Helvetica', fontSize=8, textColor=TEXT_DARK)

    story.append(Paragraph(setting.institute_name.upper(), title_style))
    story.append(Paragraph(title.upper(), subtitle_style))
    
    meta_info = [
        [Paragraph(f"Report Date: {datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')}", meta_style), 
         Paragraph(f"Currency: {setting.currency} | System Session: {setting.session_year}", meta_style)]
    ]
    meta_table = Table(meta_info, colWidths=[260, 260])
    meta_table.setStyle(TableStyle([
        ('BOTTOMPADDING', (0,0), (-1,-1), 10),
    ]))
    story.append(meta_table)

    col_count = len(headers)
    col_width = 520.0 / col_count
    col_widths = [col_width] * col_count

    table_content = []
    table_content.append([Paragraph(h, h_style) for h in headers])
    
    for row in data:
        row_cells = []
        for cell in row:
            row_cells.append(Paragraph(str(cell), c_style))
        table_content.append(row_cells)

    report_table = Table(table_content, colWidths=col_widths)
    report_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), PRIMARY_COLOR),
        ('GRID', (0,0), (-1,-1), 0.5, colors.HexColor('#e2e8f0')),
        ('PADDING', (0,0), (-1,-1), 6),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('ROWBACKGROUNDS', (0,1), (-1,-1), [colors.white, colors.HexColor('#f8fafc')]),
    ]))
    story.append(report_table)
    
    doc.build(story)
    buffer.seek(0)
    return buffer
