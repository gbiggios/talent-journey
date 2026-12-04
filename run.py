from app import create_app
import os

app = create_app()

if __name__ == "__main__":
    # Configura el puerto dinámico para Render o usa el 5000 como predeterminado para desarrollo local
    port = int(os.environ.get("PORT", 5000))
    
    # Modo debug solo si FLASK_DEBUG=1 en .env (nunca en producción)
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host="127.0.0.1" if debug else "0.0.0.0", port=port, debug=debug)
