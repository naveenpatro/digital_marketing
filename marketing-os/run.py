"""
Application Entry Point
Run the Flask development server: python run.py
"""
import os
from app import create_app

# Create Flask app
app = create_app()

if __name__ == '__main__':
    # Get configuration from environment
    host = os.getenv('FLASK_HOST', '0.0.0.0')
    port = int(os.getenv('FLASK_PORT', 5000))
    debug = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'

    print(f"""
╔═══════════════════════════════════════════════════════════╗
║                   MARKETING OS                             ║
║           Autonomous Marketing Automation                  ║
╠═══════════════════════════════════════════════════════════╣
║  Server running on: http://{host}:{port}                  
║  Login with:                                               ║
║    Email: demo@fashionhub.com                              ║
║    Password: demo123                                       ║
╠═══════════════════════════════════════════════════════════╣
║  Remember to also run: python worker.py                    ║
║  (In a separate terminal for background tasks)             ║
╚═══════════════════════════════════════════════════════════╝
    """)

    # Run the app
    app.run(host=host, port=port, debug=debug)
