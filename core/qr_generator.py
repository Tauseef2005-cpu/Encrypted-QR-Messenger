"""
QR Code generator module for Encrypted QR Messenger.
Generates custom-styled, high-resolution QR codes with center logos, custom hex colors,
and supports export in PNG, SVG, and PDF sheet formats.
"""

import os
import io
import logging
from typing import Optional, Tuple
import qrcode
from qrcode.image.styledpil import StyledPilImage
from qrcode.image.styles.moduledrawers import RoundedModuleDrawer, SquareModuleDrawer
from PIL import Image, ImageDraw
from fpdf import FPDF

from core.storage import get_qr_file_path, ensure_directories_exist

logger = logging.getLogger(__name__)


def hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    """Converts hex color string (#RRGGBB) to RGB tuple."""
    hex_color = hex_color.lstrip('#')
    if len(hex_color) == 3:
        hex_color = ''.join([c * 2 for c in hex_color])
    return tuple(int(hex_color[i:i+2], 16) for i in (0, 2, 4))


def generate_qr_image(
    data_url: str,
    fill_color: str = "#00f3ff",
    back_color: str = "#080911",
    logo_bytes: Optional[bytes] = None,
    logo_path: Optional[str] = None,
    rounded: bool = True,
    box_size: int = 10
) -> Image.Image:
    """
    Generates a PIL Image of a high-resolution QR code containing data_url.
    Supports custom module colors, background color, rounded modules, and center logo.
    """
    qr = qrcode.QRCode(
        version=None,  # Automatic size discovery
        error_correction=qrcode.constants.ERROR_CORRECT_H,  # High error correction for logo overlay
        box_size=box_size,
        border=3,
    )
    qr.add_data(data_url)
    qr.make(fit=True)

    fill_rgb = hex_to_rgb(fill_color)
    back_rgb = hex_to_rgb(back_color)

    # Generate basic QR matrix
    qr_img = qr.make_image(fill_color=fill_rgb, back_color=back_rgb).convert('RGBA')

    # Load center logo if provided
    logo_img: Optional[Image.Image] = None
    if logo_bytes:
        try:
            logo_img = Image.open(io.BytesIO(logo_bytes)).convert("RGBA")
        except Exception as e:
            logger.error(f"Error opening logo bytes: {e}")
    elif logo_path and os.path.exists(logo_path):
        try:
            logo_img = Image.open(logo_path).convert("RGBA")
        except Exception as e:
            logger.error(f"Error opening logo file {logo_path}: {e}")

    # Overlay center logo with clean padding
    if logo_img:
        qr_width, qr_height = qr_img.size
        # Logo size: ~22% of QR code width
        logo_size = int(qr_width * 0.22)
        logo_img = logo_img.resize((logo_size, logo_size), Image.Resampling.LANCZOS)

        # Create a background badge behind logo
        badge_size = logo_size + 12
        badge = Image.new("RGBA", (badge_size, badge_size), back_rgb + (255,))
        
        # Optional rounded corners for badge
        badge_draw = ImageDraw.Draw(badge)
        badge_draw.rectangle([0, 0, badge_size, badge_size], outline=fill_rgb, width=2)

        # Position calculations
        pos_badge = ((qr_width - badge_size) // 2, (qr_height - badge_size) // 2)
        pos_logo = ((qr_width - logo_size) // 2, (qr_height - logo_size) // 2)

        qr_img.paste(badge, pos_badge)
        qr_img.paste(logo_img, pos_logo, logo_img)

    return qr_img


def save_qr_code(
    unique_id: str,
    data_url: str,
    fill_color: str = "#00f3ff",
    back_color: str = "#080911",
    logo_bytes: Optional[bytes] = None
) -> str:
    """
    Generates and saves standard PNG QR image to disk.
    Returns path to saved file.
    """
    ensure_directories_exist()
    qr_img = generate_qr_image(
        data_url=data_url,
        fill_color=fill_color,
        back_color=back_color,
        logo_bytes=logo_bytes
    )
    png_path = get_qr_file_path(unique_id, "png")
    qr_img.save(png_path, "PNG")
    logger.info(f"Saved QR code PNG to {png_path}")
    return png_path


def export_qr_to_svg(
    data_url: str,
    fill_color: str = "#00f3ff",
    back_color: str = "#080911"
) -> str:
    """
    Generates SVG format string for the QR code.
    """
    import qrcode.image.svg
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(data_url)
    qr.make(fit=True)

    factory = qrcode.image.svg.SvgPathImage
    svg_img = qr.make_image(image_factory=factory, fill_color=fill_color, back_color=back_color)
    
    stream = io.BytesIO()
    svg_img.save(stream)
    return stream.getvalue().decode('utf-8')


def export_qr_to_pdf(
    title: str,
    unique_id: str,
    data_url: str,
    fill_color: str = "#00f3ff",
    back_color: str = "#080911",
    logo_bytes: Optional[bytes] = None
) -> bytes:
    """
    Generates a printable PDF document containing the QR code and title.
    Returns PDF bytes.
    """
    qr_img = generate_qr_image(
        data_url=data_url,
        fill_color=fill_color,
        back_color=back_color,
        logo_bytes=logo_bytes
    )
    
    # Save temporary PNG in buffer
    img_buffer = io.BytesIO()
    qr_img.save(img_buffer, format="PNG")
    img_buffer.seek(0)
    
    pdf = FPDF(orientation='P', unit='mm', format='A4')
    pdf.add_page()
    
    # Background styling
    pdf.set_fill_color(8, 9, 17) # Dark background
    pdf.rect(0, 0, 210, 297, 'F')
    
    # Header Title
    pdf.set_font("Helvetica", style="B", size=24)
    pdf.set_text_color(0, 243, 255) # Cyber Cyan
    pdf.cell(0, 20, "Encrypted QR Messenger", new_x="LMARGIN", new_y="NEXT", align="C")
    
    pdf.set_font("Helvetica", style="I", size=12)
    pdf.set_text_color(148, 163, 184)
    pdf.cell(0, 10, f"Secret Title: {title}", new_x="LMARGIN", new_y="NEXT", align="C")
    pdf.cell(0, 10, f"Reference ID: {unique_id}", new_x="LMARGIN", new_y="NEXT", align="C")
    
    # Insert QR Image in center
    temp_img_path = get_qr_file_path(f"temp_pdf_{unique_id}", "png")
    qr_img.save(temp_img_path)
    
    pdf.image(temp_img_path, x=55, y=70, w=100)
    
    # Security Notice
    pdf.set_y(180)
    pdf.set_font("Helvetica", style="B", size=11)
    pdf.set_text_color(255, 42, 95)
    pdf.cell(0, 10, "SECURITY NOTICE", new_x="LMARGIN", new_y="NEXT", align="C")
    
    pdf.set_font("Helvetica", size=10)
    pdf.set_text_color(200, 200, 200)
    pdf.multi_cell(0, 6, "This QR Code encodes an encrypted reference to a confidential package.\nNo raw secret data or passwords are stored inside this QR code.\nScan with the Encrypted QR Messenger app and enter the decryption password to unlock.", align="C")
    
    # Cleanup temp PDF image
    if os.path.exists(temp_img_path):
        try:
            os.remove(temp_img_path)
        except Exception:
            pass

    return bytes(pdf.output())
