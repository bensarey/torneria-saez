# Tornería Sáez

Plataforma web para un taller de tornería: catálogo público de trabajos con precios, registro de clientes,
solicitud de trabajos ("pegas") con material y despacho, negociación de fecha/precio, panel de administración,
PDFs (ReportLab) y notificaciones por correo.

**Stack:** Python 3.10+ · Flask · SQLAlchemy (SQLite) · Flask-Login · Flask-WTF · Tailwind CSS (CDN) · ReportLab

## Ejecutar desde GitHub

```bash
git clone https://github.com/TU_USUARIO/torneria-saez.git
cd torneria-saez

python -m venv .venv
source .venv/bin/activate          # Windows (PowerShell): .venv\Scripts\Activate.ps1
pip install -r requirements.txt

cp .env.example .env               # Windows: copy .env.example .env   (y edítalo)
flask --app run crear-admin        # crea el usuario administrador
flask --app run cargar-ejemplos    # (opcional) catálogo de ejemplo
python run.py                      # abre http://127.0.0.1:5000
```

## Uso
- **Clientes:** Registrarse → Solicitar trabajo → Mis pedidos (aceptar o cancelar propuestas).
- **Administrador:** inicia sesión con `ADMIN_EMAIL` / `ADMIN_PASSWORD` → *Solicitudes* y *Catálogo y precios*.

## Correo (opcional)
Completa `MAIL_*` y `ADMIN_NOTIFY_EMAIL` en `.env`. Con Gmail usa una *contraseña de aplicación*
(Cuenta Google → Seguridad → Verificación en 2 pasos → Contraseñas de aplicaciones).
Si no configuras SMTP, la app funciona igual y solo registra un aviso en consola.

## Estructura
```
app/blueprints/  publico, auth, cliente, admin     app/services/  correo.py, pdf.py
app/models.py    Usuario, TrabajoComun, Pedido     app/templates/ vistas con Tailwind
```

## Seguridad antes de publicar
- `.env`, `instance/` y `uploads/` están en `.gitignore`: nunca los subas.
- Usa una `SECRET_KEY` larga y aleatoria y cambia `ADMIN_PASSWORD`.
- En producción usa un servidor WSGI (ej. `gunicorn "app:create_app()"`) y HTTPS, y no `debug=True`.
