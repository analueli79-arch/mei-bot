from flask import Flask, request
import requests
import time

app = Flask(__name__)
# URL del bot en tu servidor
API = "http://localhost:3000"
# Diccionario para rastrear stickers por usuario
stickers = {}

@app.route('/w', methods=['POST'])
def webhook():
    data = request.json
    # Solo procesamos si es un mensaje
    if data.get('type') != 'message':
        return "OK", 200
    
    m = data['payload']
    cid = m['chatId']
    uid = m.get('participant', m['from'])
    mid = m['id']

    # Solo actuar en grupos y si el mensaje no es del propio bot
    if '@g.us' in cid and not m.get('fromMe'):
        try:
            # Obtener admins para que ellos sí puedan mandar links/stickers
            res = requests.get(f"{API}/api/groups/{cid}").json()
            admins = [p['id'] for p in res.get('participants', []) if p.get('isAdmin') or p.get('isSuperAdmin')]
            
            if uid not in admins:
                # REGLA 1: Borrar si hay links (http o https)
                if "http" in (m.get('body') or "").lower():
                    print(f"Borrando link de {uid}")
                    requests.post(f"{API}/api/deleteMessage", json={"chatId":cid,"messageId":mid,"session":"default"})
                    return "DELETED", 200
                
                # REGLA 2: Borrar si es spam de stickers (más de 2 por minuto)
                if m.get('type') == 'sticker':
                    now = time.time()
                    user_s = stickers.get(uid, [])
                    # Mantener solo los últimos 60 segundos
                    user_s = [t for t in user_s if now - t < 60]
                    
                    if len(user_s) >= 2:
                        print(f"Borrando sticker por spam de {uid}")
                        requests.post(f"{API}/api/deleteMessage", json={"chatId":cid,"messageId":mid,"session":"default"})
                    else:
                        user_s.append(now)
                        stickers[uid] = user_s
        except Exception as e:
            print(f"Error: {e}")

    return "OK", 200

if __name__ == '__main__':
    app.run(port=4000)
