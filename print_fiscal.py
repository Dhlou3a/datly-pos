import os
import socket
import webbrowser
from datetime import datetime
import tempfile
import json
from database import get_settings, get_setting

try:
    import win32print
    import win32ui
except ImportError:
    win32print = None

def direct_thermal_print(content, printer_name=None):
    """
    Sends raw ESC/POS or text content directly to a configured thermal printer
    (Network IP:9100 or USB/Windows printer via win32print).
    """
    raw_bytes = content.encode('cp858', errors='replace') if isinstance(content, str) else bytes(content)

    # 1. Check saved Network Printer mode (Ethernet / Wi-Fi ESC/POS port 9100)
    try:
        prn_mode = (get_setting("printer_mode", "usb") or "usb").strip().lower()
    except Exception:
        prn_mode = "usb"

    if prn_mode == "network" and not printer_name:
        ip = (get_setting("printer_ip", "") or "").strip()
        try:
            port = int(get_setting("printer_port", "9100") or 9100)
        except Exception:
            port = 9100
        if ip:
            try:
                with socket.create_connection((ip, port), timeout=3) as sock:
                    sock.sendall(raw_bytes)
                return True
            except Exception as e:
                print(f"Network thermal printing failed ({ip}:{port}): {e}")
                return False

    # 2. USB / Windows Local Printer via win32print
    if not win32print:
        print("win32print not available. Falling back to browser printing.")
        return False

    if not printer_name:
        try:
            saved_name = (get_setting("printer_name", "") or "").strip()
            if saved_name:
                printer_name = saved_name
        except Exception:
            pass

    if not printer_name:
        # Try to find a thermal printer by name heuristics
        printers = [p[2] for p in win32print.EnumPrinters(2)]
        printer_name = next((p for p in printers if "POS" in p.upper() or "THERMAL" in p.upper() or "80MM" in p.upper() or "XP-" in p.upper()), None)

    if not printer_name:
        # Last resort: default printer
        printer_name = win32print.GetDefaultPrinter()

    try:
        hPrinter = win32print.OpenPrinter(printer_name)
        try:
            hJob = win32print.StartDocPrinter(hPrinter, 1, ("Datly Supermarket Ticket", None, "RAW"))
            try:
                win32print.StartPagePrinter(hPrinter)
                win32print.WritePrinter(hPrinter, raw_bytes)
                win32print.EndPagePrinter(hPrinter)
            finally:
                win32print.EndDocPrinter(hPrinter)
        finally:
            win32print.ClosePrinter(hPrinter)
        return True
    except Exception as e:
        print(f"Direct printing failed: {e}")
        return False

def open_cash_drawer(printer_name=None):
    """
    Sends the ESC/POS pulse command to open the cash drawer.
    Standard ESC/POS: ESC p m t1 t2 (\x1b\x70\x00\x19\xfa)
    Falls back to a visual simulation if no printer is connected.
    """
    # ESC p 0 25 250 (raw bytes — must NOT be text-encoded!)
    kick_command = b"\x1b\x70\x00\x19\xfa"
    success = direct_thermal_print(kick_command, printer_name)
    if not success:
        # No real printer detected — show visual simulation
        _simulate_cash_drawer()
    return success


def _simulate_cash_drawer():
    """Animated canvas simulation of a cash drawer opening."""
    import tkinter as tk

    def show():
        W, H = 420, 280
        win = tk.Toplevel()
        win.title("Simulation — Tiroir Caisse")
        win.geometry(f"{W}x{H}")
        win.configure(bg="#1a1a2e")
        win.resizable(False, False)
        win.attributes("-topmost", True)
        win.update_idletasks()
        x = (win.winfo_screenwidth() - W) // 2
        y = (win.winfo_screenheight() - H) // 2
        win.geometry(f"{W}x{H}+{x}+{y}")

        canvas = tk.Canvas(win, width=W, height=H, bg="#1a1a2e", highlightthickness=0)
        canvas.pack(fill="both", expand=True)

        # --- Static register body ---
        # Base body
        canvas.create_rectangle(60, 60, 360, 200, fill="#2c2c54", outline="#7f8fa6", width=2, tags="body")
        # Top panel (display area)
        canvas.create_rectangle(70, 68, 350, 110, fill="#0f3460", outline="#4a69bd", width=1)
        canvas.create_text(210, 89, text="DATLY SUPERMARKET", font=("Courier", 10, "bold"),
                           fill="#00d2d3")
        # Keys panel sketch
        for i in range(4):
            for j in range(6):
                canvas.create_rectangle(75 + j*46, 118 + i*18,
                                        115 + j*46, 132 + i*18,
                                        fill="#3d3d6b", outline="#5c5c8a", width=1)

        # Drawer slot (closed at start) — this is drawn OVER the body
        drawer_y_start = 185
        drawer_height = 28
        drawer = canvas.create_rectangle(80, drawer_y_start,
                                          340, drawer_y_start + drawer_height,
                                          fill="#4a4a8a", outline="#a29bfe", width=2,
                                          tags="drawer")
        # Handle on drawer
        handle = canvas.create_rectangle(185, drawer_y_start + 8,
                                          235, drawer_y_start + 18,
                                          fill="#a29bfe", outline="#6c5ce7", width=2,
                                          tags="handle")

        # Labels
        status_label = canvas.create_text(210, 240,
                                          text="⏳ Ouverture du tiroir...",
                                          font=("Segoe UI", 11, "bold"),
                                          fill="#ffeaa7")
        canvas.create_text(210, 258,
                           text="(Mode simulation — pas d'imprimante)",
                           font=("Segoe UI", 7), fill="#636e72")

        # --- Animation: slide drawer down ---
        slide_target = H - 40      # how far down the drawer goes
        slide_steps  = 22           # number of animation frames
        slide_per    = (slide_target - drawer_y_start) / slide_steps
        step         = [0]

        def animate():
            if step[0] < slide_steps:
                dy = slide_per
                canvas.move("drawer", 0, dy)
                canvas.move("handle", 0, dy)
                step[0] += 1
                win.after(30, animate)
            else:
                # Drawer fully open
                canvas.itemconfig(status_label,
                                  text="✅ Tiroir Ouvert !",
                                  fill="#55efc4")
                # Open bills/cash visuals inside drawer
                current_y = canvas.coords("drawer")[1]
                for ci, col in enumerate(["#fdcb6e", "#00b894", "#fdcb6e", "#0984e3", "#fdcb6e"]):
                    canvas.create_rectangle(90 + ci*50, current_y + 5,
                                             130 + ci*50, current_y + 22,
                                             fill=col, outline="white", width=1)
                win.after(2000, win.destroy)

        win.after(200, animate)

    try:
        import tkinter as tk
        root = tk._default_root
        if root:
            root.after(0, show)
        else:
            show()
    except Exception:
        pass

def generate_escpos_ticket(sale_ref, cart_items, total_amount, payment_method, change_due=0, client_info=None, timbre_amount=0.0):
    """
    Generates raw ESC/POS formatted string for 80mm thermal printers.
    Optimized for Tunisian Fiscal Standards.
    Accepts optional client_info dictionary (nom, adresse, telephone) and explicit timbre_amount (default 0.0).
    """
    settings = get_settings()
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    # ESC/POS Commands
    ESC = "\x1b"
    GS = "\x1d"
    INIT_CP858 = f"{ESC}@{ESC}t\x13"  # Reset printer + select CP858 (French accents)
    BOLD_ON = f"{ESC}E\x01"
    BOLD_OFF = f"{ESC}E\x00"
    CENTER = f"{ESC}a\x01"
    LEFT = f"{ESC}a\x00"
    RIGHT = f"{ESC}a\x02"
    LARGE = f"{GS}!\x11" 
    NORMAL = f"{GS}!\x00"
    CUT = f"{ESC}m"

    width_mm = str(settings.get('printer_width', '80') or '80').strip()
    line_w = 32 if width_mm == "58" else 42
    name_w = line_w - 14  # 18 for 58mm, 28 for 80mm
    sep = "-" * line_w
    
    company = settings.get('business_name', 'DATLY ENTERPRISE').upper()
    address = settings.get('business_address', '')
    mf = settings.get('business_mf', '')
    phone = settings.get('business_phone', '')
    email = settings.get('business_email', '')
    
    # Calculate precision totals from items using each item's actual tva_rate
    total_ht = 0.0
    total_tva = 0.0
    total_fodec = 0.0
    for item in cart_items:
        line_ttc = item.get('line_ttc', item['price'] * item['quantity'])
        tva_rate_pct = float(item.get('tva_rate', 19) or 0)
        divisor = 1.0 + (tva_rate_pct / 100.0)
        l_ht = item.get('line_ht', line_ttc / divisor if divisor > 0 else line_ttc)
        l_tva = item.get('line_tva', line_ttc - l_ht)
        l_fodec = item.get('line_fodec', 0.0)
        total_ht += l_ht
        total_tva += l_tva
        total_fodec += l_fodec
    
    # Only include Timbre Fiscal if explicitly collected/passed (> 0)
    timbre = float(timbre_amount or 0.0) if (timbre_amount and float(timbre_amount) > 0) else 0.000
    net_a_payer = total_amount + timbre

    lines = []
    lines.append(INIT_CP858 + CENTER + BOLD_ON + LARGE + company + NORMAL + BOLD_OFF)
    if address: lines.append(CENTER + address)
    if mf: lines.append(CENTER + f"MF: {mf}")
    if phone: lines.append(CENTER + f"Tel: {phone}")
    if email: lines.append(CENTER + f"Email: {email}")
    lines.append(CENTER + sep)
    lines.append(CENTER + BOLD_ON + "TICKET DE CAISSE" + BOLD_OFF)
    lines.append(LEFT + f"REF: {sale_ref}")
    lines.append(LEFT + f"Date: {now}")
    
    # Optional Client Info
    if client_info:
        lines.append(LEFT + sep)
        lines.append(LEFT + BOLD_ON + "CLIENT: " + str(client_info.get('nom', '')).upper() + BOLD_OFF)
        if client_info.get('adresse'):
            lines.append(LEFT + f"Adr: {client_info.get('adresse')}")
        if client_info.get('telephone'):
            lines.append(LEFT + f"Tel: {client_info.get('telephone')}")
            
    lines.append(LEFT + sep)
    
    # Header for items
    lines.append(LEFT + "ARTICLE".ljust(name_w) + "QTE".rjust(4) + "TOTAL".rjust(10))
    
    for item in cart_items:
        name = str(item['name'])[:name_w - 1]
        qty = f"{item['quantity']:.0f}" if float(item['quantity']).is_integer() else f"{item['quantity']:.3f}"
        line_val = float(item.get('line_ttc', item['price'] * item['quantity']))
        line_total = f"{line_val:.3f}"
        lines.append(LEFT + name.ljust(name_w) + qty.rjust(4) + line_total.rjust(10))
        
    lines.append(LEFT + sep)
    lines.append(RIGHT + f"TOTAL HT: {total_ht:.3f}")
    if total_fodec > 0:
        lines.append(RIGHT + f"FODEC (1%): {total_fodec:.3f}")
    lines.append(RIGHT + f"TOTAL TVA: {total_tva:.3f}")
    if timbre > 0:
        lines.append(RIGHT + f"Timbre Fiscal: {timbre:.3f}")
    
    lines.append(RIGHT + BOLD_ON + LARGE + f"NET A PAYER: {net_a_payer:.3f} DT" + NORMAL + BOLD_OFF)
    lines.append(LEFT + sep)
    lines.append(LEFT + f"Mode: {payment_method}")
    lines.append(LEFT + f"Recu: {total_amount:.3f}")
    lines.append(LEFT + f"Rendu: {change_due:.3f}")
    
    # Add QR or Barcode if needed, but keeping it simple for now
    footer = settings.get('ticket_footer', 'MERCI DE VOTRE VISITE\nA BIENTOT')
    lines.append(CENTER + f"\n{footer}\n\n\n\n" + CUT)
    
    return "\n".join(lines)

def print_fiscal_ticket(sale_ref, cart_items, total_amount, payment_method, change_due=0, mode="auto", client_info=None, timbre_amount=0.0):
    """
    Main entry point for printing. Tries direct thermal printing first if mode is auto.
    Includes automatic cash drawer kicking (Command: 27 112 0 25 250).
    """
    
    # Trigger cash drawer for Cash or Mixed payments if enabled in Matériel settings
    is_cash = any(x in payment_method.upper() for x in ["ESPECE", "ESPÈCE", "CASH", "MIXTE"])
    auto_drawer = True
    try:
        auto_drawer = get_setting("drawer_auto_open", "1") != "0"
    except Exception:
        pass
    if is_cash and auto_drawer and sale_ref != "PROFORMA": # Don't open drawer for proforma/pre-tickets
        open_cash_drawer()

    if mode in ["auto", "direct"]:
        escpos_content = generate_escpos_ticket(sale_ref, cart_items, total_amount, payment_method, change_due, client_info, timbre_amount=timbre_amount)
        if direct_thermal_print(escpos_content):
            print("Ticket printed silently via ESC/POS.")
            return "direct"

    # Fallback to HTML/Browser printing
    settings = get_settings()
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    timbre = float(timbre_amount or 0.0) if (timbre_amount and float(timbre_amount) > 0) else 0.000
    
    html = f"""
    <html>
    <head>
        <style>
            @page {{ margin: 0; }}
            body {{ 
                width: 80mm; 
                font-family: 'Courier New', monospace; 
                font-size: 12px; 
                padding: 5mm;
                line-height: 1.2;
            }}
            .center {{ text-align: center; }}
            .bold {{ font-weight: bold; font-size: 14px; }}
            .line {{ border-bottom: 1px dashed black; margin: 5px 0; }}
            .flex {{ display: flex; justify-content: space-between; }}
            table {{ width: 100%; font-size: 11px; }}
            th {{ text-align: left; border-bottom: 1px solid black; }}
            .total {{ font-size: 16px; font-weight: bold; margin-top: 10px; }}
        </style>
    </head>
    <body>
        <div class="center">
            <div class="bold">{settings.get('business_name', 'DATLY ENTERPRISE')}</div>
            <div>{settings.get('business_address', '')}</div>
            <div>MF: {settings.get('business_mf', '')}</div>
            <div>TEL: {settings.get('business_phone', '')}</div>
            {f'<div>Email: {settings.get("business_email")}</div>' if settings.get("business_email") else ''}
        </div>
        
        <div class="line"></div>
        <div class="center">TICKET DE CAISSE</div>
        <div class="flex"><span>REF: {sale_ref}</span><span>{now}</span></div>
        <div class="line"></div>
        
        <table>
            <thead><tr><th>DESIG</th><th>QTE</th><th>PU</th><th>TOT</th></tr></thead>
            <tbody>
    """
    
    for item in cart_items:
        html += f"""
            <tr>
                <td>{item['name'][:15]}</td>
                <td>{item['quantity']}</td>
                <td>{item['price']:.3f}</td>
                <td style="text-align:right">{(item['price'] * item['quantity']):.3f}</td>
            </tr>
        """
        
    html += f"""
            </tbody>
        </table>
        
        <div class="line"></div>
        <div class="flex total"><span>NET A PAYER:</span><span>{(total_amount + timbre):.3f} DT</span></div>
        
        <div class="line"></div>
        <div class="flex"><span>Mode: {payment_method}</span><span>Recu: {total_amount:.3f}</span></div>
        <div class="flex"><span>Rendu:</span><span>{change_due:.3f}</span></div>
        
        <div class="line"></div>
        <div class="center" style="margin-top:20px">MERCI DE VOTRE VISITE<br>A BIENTOT</div>
        <script>window.onload = function() {{ window.print(); }}</script>
    </body>
    </html>
    """
    
    return _open_in_browser(html, "ticket")

def print_z_report(z_data):
    """
    Generates a Z-Report. Could also be refactored for direct printing if needed.
    """
    settings = get_settings()
    now = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
    
    html = f"""
    <html>
    <head>
        <title>Rapport Z N°{z_data.get('z_number', '0000')}</title>
        <style>
            body {{ font-family: sans-serif; padding: 40px; color: #333; }}
            .header {{ text-align: center; border-bottom: 3px double #000; padding-bottom: 20px; }}
            .title {{ font-size: 24px; font-weight: bold; margin: 20px 0; }}
            .section {{ margin-top: 30px; border: 1px solid #ccc; padding: 15px; border-radius: 5px; }}
            .row {{ display: flex; justify-content: space-between; padding: 5px 0; border-bottom: 1px solid #eee; }}
        </style>
    </head>
    <body>
        <div class="header">
            <h1>{settings.get('company_name', '')}</h1>
            <p>MF: {settings.get('company_mf', '')}</p>
        </div>
        
        <div style="text-align: center;">
            <div class="title">RAPPORT JOURNALIER (Z)</div>
            <p>Clôturé le: {now}</p>
        </div>
        
        <div class="section">
            <div class="row"><span>Ventes Brutes TTC:</span><span>{z_data.get('software_total', 0):.3f} DT</span></div>
            <div class="row"><span>Total Physique:</span><span>{z_data.get('physical_total', 0):.3f} DT</span></div>
        </div>
        
        <script>window.onload = function() {{ window.print(); }}</script>
    </body>
    </html>
    """
    
    return _open_in_browser(html, "zreport")

def _open_in_browser(html, prefix):
    filename = f"{prefix}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.html"
    filepath = os.path.join(tempfile.gettempdir(), filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    webbrowser.open(f"file://{filepath}")
    return filepath
