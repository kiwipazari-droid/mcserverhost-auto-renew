import requests
import schedule
import time
import logging
import os
from datetime import datetime
from flask import Flask, jsonify
from threading import Thread

# Flask app (Render için gerekli)
app = Flask(__name__)

# Log ayarları
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)

# Çevre değişkenleri - Render dashboard'da ayarlayacağız
MCSERVER_URL = "https://www.mcserverhost.com"
SERVER_ID = os.getenv('SERVER_ID', '46465985')  # Senin server ID'n
USERNAME = os.getenv('USERNAME', '')  # MCServerHost kullanıcı adın
PASSWORD = os.getenv('PASSWORD', '')  # MCServerHost şifren

class MCServerHostRenewer:
    def __init__(self):
        self.session = requests.Session()
        
        # Network bilgilerinden aldığım headers
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/135.0.0.0 Safari/537.36',
            'Accept': '*/*',
            'Accept-Encoding': 'gzip, deflate, br, zstd',
            'Accept-Language': 'tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7',
            'Connection': 'keep-alive',
            'Content-Type': 'text/plain; charset=utf-8',
            'Origin': 'https://www.mcserverhost.com',
            'Referer': f'https://www.mcserverhost.com/servers/{SERVER_ID}/dashboard',
            'Sec-Ch-Ua': '"Opera";v="120", "Not A(Brand";v="8", "Chromium";v="135"',
            'Sec-Ch-Ua-Mobile': '20',
            'Sec-Ch-Ua-Platform': '"Windows"',
            'Sec-Fetch-Dest': 'empty',
            'Sec-Fetch-Mode': 'cors',
            'Sec-Fetch-Site': 'same-origin',
            'X-Requested-With': 'XMLHttpRequest'
        })
        
        self.logged_in = False
    
    def login(self):
        """MCServerHost'a giriş yap"""
        if not USERNAME or not PASSWORD:
            logging.error("Username veya password çevre değişkenlerinde ayarlanmamış!")
            return False
            
        try:
            # Önce login sayfasına git (CSRF token almak için)
            login_page = self.session.get(f"{MCSERVER_URL}/auth/login")
            
            if login_page.status_code != 200:
                logging.error(f"Login sayfası açılamadı: {login_page.status_code}")
                return False
            
            # Login verilerini hazırla
            login_data = {
                'email': USERNAME,
                'password': PASSWORD,
                '_token': self.extract_csrf_token(login_page.text)
            }
            
            # Login isteği gönder
            login_response = self.session.post(
                f"{MCSERVER_URL}/auth/login", 
                data=login_data,
                allow_redirects=True
            )
            
            # Başarılı login kontrolü
            if 'dashboard' in login_response.url or login_response.status_code == 200:
                self.logged_in = True
                logging.info("✅ MCServerHost giriş başarılı!")
                return True
            else:
                logging.error(f"❌ Giriş başarısız: {login_response.status_code}")
                return False
                
        except Exception as e:
            logging.error(f"Login hatası: {e}")
            return False
    
    def extract_csrf_token(self, html_content):
        """CSRF token'ı HTML'den çıkar"""
        try:
            import re
            token_match = re.search(r'name="_token" value="([^"]+)"', html_content)
            if token_match:
                return token_match.group(1)
            
            # Alternatif method
            meta_match = re.search(r'<meta name="csrf-token" content="([^"]+)"', html_content)
            if meta_match:
                return meta_match.group(1)
                
        except Exception as e:
            logging.error(f"CSRF token bulunamadı: {e}")
        
        return ""
    
    def renew_server(self):
        """Server'ı renew et"""
        if not self.logged_in:
            if not self.login():
                return False
        
        try:
            # Renew URL'si
            renew_url = f"{MCSERVER_URL}/api/servers/{SERVER_ID}/subscription"
            
            logging.info(f"🔄 RENEW isteği gönderiliyor: {renew_url}")
            
            # POST isteği gönder (network bilgilerindeki gibi)
            response = self.session.post(
                renew_url,
                data="",  # Body boş
                timeout=30
            )
            
            logging.info(f"Response Status: {response.status_code}")
            logging.info(f"Response Text: {response.text[:200]}")
            
            if response.status_code == 200:
                logging.info("✅ RENEW başarılı!")
                return True
            else:
                logging.error(f"❌ RENEW başarısız: {response.status_code}")
                # Login süresi dolmuş olabilir
                if response.status_code in [401, 403]:
                    self.logged_in = False
                return False
                
        except Exception as e:
            logging.error(f"RENEW hatası: {e}")
            return False
    
    def renew_task(self):
        """Ana renew görevi"""
        logging.info(f"🤖 Auto-RENEW görevi başlıyor: {datetime.now()}")
        
        success = self.renew_server()
        
        if success:
            logging.info("✅ RENEW işlemi tamamlandı!")
        else:
            logging.error("❌ RENEW işlemi başarısız!")
            # Tekrar login dene
            self.logged_in = False

# Global renewer instance
renewer = MCServerHostRenewer()

# Flask routes
@app.route('/')
def home():
    return f"""
    <h1>🎮 MCServerHost Auto-Renew</h1>
    <p><strong>Servis Durumu:</strong> Aktif</p>
    <p><strong>Server ID:</strong> {SERVER_ID}</p>
    <p><strong>Son Kontrol:</strong> {datetime.now()}</p>
    <p><strong>Bir sonraki RENEW:</strong> Saat başı (XX:00)</p>
    <br>
    <p><a href="/manual-renew">🔄 Manuel RENEW</a></p>
    <p><a href="/health">💚 Health Check</a></p>
    <p><a href="/logs">📝 Son Log'lar</a></p>
    """

@app.route('/health')
def health():
    return jsonify({
        'status': 'ok',
        'server_id': SERVER_ID,
        'logged_in': renewer.logged_in,
        'time': datetime.now().isoformat()
    })

@app.route('/manual-renew')
def manual_renew():
    """Manuel renew tetikle"""
    success = renewer.renew_task()
    return jsonify({
        'message': 'Manuel RENEW tetiklendi',
        'success': success,
        'time': datetime.now().isoformat()
    })

@app.route('/logs')
def show_logs():
    """Basit log gösterimi"""
    try:
        with open('app.log', 'r') as f:
            logs = f.readlines()[-50:]  # Son 50 satır
        return '<pre>' + ''.join(logs) + '</pre>'
    except:
        return '<pre>Henüz log bulunmuyor</pre>'

def run_scheduler():
    """Scheduler thread'i"""
    logging.info("🚀 MCServerHost Auto-Renew başlatılıyor...")
    
    # İlk test (5 dakika bekle - Render'in başlatma süresi için)
    time.sleep(300)
    logging.info("🧪 İlk test RENEW yapılıyor...")
    renewer.renew_task()
    
    # Saat başı planla
    schedule.every().hour.at(":00").do(renewer.renew_task)
    
    logging.info("⏰ Scheduler aktif - Her saat başı RENEW yapılacak")
    
    while True:
        schedule.run_pending()
        time.sleep(60)  # Her dakika kontrol et

if __name__ == '__main__':
    # Scheduler'ı ayrı thread'de çalıştır
    scheduler_thread = Thread(target=run_scheduler, daemon=True)
    scheduler_thread.start()
    
    # Flask uygulamasını başlat
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port, debug=False)