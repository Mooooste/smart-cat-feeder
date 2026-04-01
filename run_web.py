"""Entry point for the Smart Cat Feeder web dashboard."""

from src.api import create_app

app = create_app()

if __name__ == "__main__":
    print("Starting Smart Cat Feeder Dashboard...")
    print("Open http://localhost:5000 in your browser")
    print("On mobile (same Wi-Fi): http://<your-ip>:5000")
    app.run(host="0.0.0.0", port=5000, debug=True)
