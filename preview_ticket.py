import os
import webbrowser
import tempfile
from datetime import datetime
from database import get_settings

def generate_preview():
    # Fetch real settings from the database
    settings = get_settings()
    
    business_name = settings.get("business_name", "VOTRE COMMERCE").upper()
    address = settings.get("business_address", "ADRESSE NON DÉFINIE")
    phone = settings.get("business_phone", "00 000 000")
    mf = settings.get("business_mf", "---")
    email = settings.get("business_email", "")
    footer = settings.get("ticket_footer", "Merci de votre visite! A bientôt")
    
    sale_ref = "TICK-20240228-001"
    now = datetime.now().strftime("%d/%m/%Y %H:%M")
    
    cart_items = [
        {'name': 'YAOURT NATUREL', 'quantity': 10, 'price': 0.450},
        {'name': 'PAIN DE MIE', 'quantity': 1, 'price': 2.500},
        {'name': 'EAU MINERALE 1.5L', 'quantity': 6, 'price': 0.850},
        {'name': 'COUSCOUS 1KG', 'quantity': 2, 'price': 1.200},
    ]
    
    total_ht = 11.850
    total_tva = 2.250
    total_amount = 14.100
    try:
        from database import get_setting
        timbre = float(get_setting('timbre_fiscal', 1.000) or 1.000)
    except Exception:
        timbre = 1.000
    net_a_payer = total_amount + timbre
    
    html = f"""
    <html>
    <head>
        <style>
            body {{ 
                width: 300px; 
                font-family: 'Courier New', monospace; 
                font-size: 13px; 
                padding: 20px;
                border: 1px solid #ccc;
                margin: 20px auto;
                background: #fff;
                box-shadow: 0 0 10px rgba(0,0,0,0.1);
            }}
            .center {{ text-align: center; }}
            .bold {{ font-weight: bold; font-size: 16px; }}
            .line {{ border-bottom: 1px dashed black; margin: 10px 0; }}
            .flex {{ display: flex; justify-content: space-between; }}
            table {{ width: 100%; font-size: 12px; border-collapse: collapse; }}
            th {{ text-align: left; border-bottom: 1px solid black; }}
            .total {{ font-size: 18px; font-weight: bold; margin-top: 15px; border-top: 2px solid black; padding-top: 5px; }}
            .footer {{ margin-top: 30px; font-style: italic; font-size: 11px; }}
        </style>
    </head>
    <body>
        <div class="center">
            <div class="bold">{business_name}</div>
            <div>{address}</div>
            <div>MF: {mf}</div>
            <div>TEL: {phone}</div>
            <div>Email: {email}</div>
        </div>
        
        <div class="line"></div>
        <div class="center" style="font-weight:bold">TICKET DE CAISSE</div>
        <div class="flex"><span>REF: {sale_ref}</span><span>{now}</span></div>
        <div class="line"></div>
        
        <table>
            <thead><tr><th style="width:50%">DESIG</th><th>QTE</th><th style="text-align:right">TOT</th></tr></thead>
            <tbody>
    """
    
    for item in cart_items:
        html += f"""
            <tr>
                <td>{item['name']}</td>
                <td>{item['quantity']}</td>
                <td style="text-align:right">{(item['price'] * item['quantity']):.3f}</td>
            </tr>
        """
        
    html += f"""
            </tbody>
        </table>
        
        <div class="line"></div>
        <div class="flex"><span>TOTAL HT:</span><span>{total_ht:.3f}</span></div>
        <div class="flex"><span>TVA (19%):</span><span>{total_tva:.3f}</span></div>
        <div class="flex"><span>TIMBRE FISCAL:</span><span>{timbre:.3f}</span></div>
        
        <div class="flex total"><span>NET A PAYER:</span><span>{net_a_payer:.3f} DT</span></div>
        
        <div class="line"></div>
        <div class="flex"><span>MODE: ESPECE</span><span>RECU: 20.000</span></div>
        <div class="flex"><span>RENDU:</span><span>4.900</span></div>
        
        <div class="footer center">
            {footer}<br>
            *** LOGICIEL DATLY ***
        </div>
    </body>
    </html>
    """
    
    filepath = os.path.join(tempfile.gettempdir(), "ticket_preview.html")
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    
    print(f"Preview generated: {filepath}")
    webbrowser.open(f"file://{filepath}")

if __name__ == "__main__":
    generate_preview()
