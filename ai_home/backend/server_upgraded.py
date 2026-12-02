#!/usr/bin/env python3
"""
Local AI Server with .gguf support
Auto-detects .gguf file and uses it if available
"""
import os
import json
import http.server
import socketserver
from urllib.parse import urlparse, parse_qs
from datetime import datetime

# Auto-detect .gguf file
def find_gguf_file():
    possible_paths = [
        'model.gguf',
        'models/model.gguf',
        os.path.expanduser('~/model.gguf'),
        os.path.expanduser('~/models/model.gguf'),
        '/workspace/model.gguf',
        '/workspace/models/model.gguf',
        '../model.gguf',
        '../models/model.gguf',
    ]

    for path in possible_paths:
        if os.path.exists(path) and os.path.isfile(path):
            # Check if it's a reasonable size for a .gguf file
            size = os.path.getsize(path)
            if size > 1000000:  # At least 1MB
                return path
    return None

gguf_path = find_gguf_file()

if gguf_path:
    print(f"🎯 .gguf upgrade detected at: {gguf_path}")
    print(f"   File size: {os.path.getsize(gguf_path) / (1024*1024):.2f} MB")
    from ai_upgraded import UpgradedAI
    ai = UpgradedAI(gguf_path=gguf_path)
else:
    print("ℹ️  No .gguf file found. Running with base AI only.")
    from ai import PrivateAI
    ai = PrivateAI()

class AIHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        try:
            if self.path == '/ai/stats':
                self.handle_stats()
            elif self.path == '/ai/health':
                self.handle_health()
            elif self.path == '/':
                self.handle_root()
            else:
                self.send_error(404, "Endpoint not found")
        except Exception as e:
            self.send_error(500, f"Internal server error: {str(e)}")

    def do_POST(self):
        try:
            if self.path == '/ai/chat':
                self.handle_chat()
            elif self.path == '/ai/memory':
                self.handle_memory()
            elif self.path == '/ai/conversation':
                self.handle_conversation()
            else:
                self.send_error(404, "Endpoint not found")
        except Exception as e:
            self.send_error(500, f"Internal server error: {str(e)}")

    def handle_root(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        gguf_status = "ACTIVE" if gguf_path else "NOT FOUND (optional)"
        self.wfile.write(json.dumps({
            'status': 'running',
            'name': 'Local AI Server - Emergency Profit Ops',
            'version': '1.0.0',
            'gguf_upgrade': gguf_status,
            'endpoints': {
                'GET /ai/health': 'Health check',
                'GET /ai/stats': 'Get AI statistics',
                'POST /ai/chat': 'Chat with AI',
                'POST /ai/memory': 'Save memory',
                'POST /ai/conversation': 'Get conversation history'
            }
        }).encode())

    def handle_health(self):
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'status': 'healthy',
            'gguf_loaded': gguf_path is not None,
            'gguf_path': gguf_path,
            'timestamp': datetime.now().isoformat()
        }).encode())

    def handle_stats(self):
        stats = ai.get_stats()
        stats['gguf_loaded'] = gguf_path is not None
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps(stats).encode())

    def handle_chat(self):
        content_length = int(self.headers.get('Content-Length', 0))
        data = json.loads(self.rfile.read(content_length))
        query = data.get('query', '')
        project = data.get('project')
        session_id = data.get('session_id')

        response = ai.generate_response(query, project, session_id)

        # Save to memory
        ai.save_memory(query, response, project)

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'text': response,
            'model': 'LocalAI-Python-Emergency-v1.0' + ('-gguf' if gguf_path else ''),
            'gguf_loaded': gguf_path is not None,
            'project': project,
            'status': 'success',
            'timestamp': datetime.now().isoformat()
        }).encode())

    def handle_memory(self):
        content_length = int(self.headers.get('Content-Length', 0))
        data = json.loads(self.rfile.read(content_length))
        query = data.get('query')
        response = data.get('response')
        project = data.get('project')
        memory_type = data.get('type', 'conversation')
        tags = data.get('tags')

        ai.save_memory(query, response, project, memory_type, tags)

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'status': 'saved',
            'query': query,
            'project': project,
            'gguf_loaded': gguf_path is not None,
            'timestamp': datetime.now().isoformat()
        }).encode())

    def handle_conversation(self):
        content_length = int(self.headers.get('Content-Length', 0))
        data = json.loads(self.rfile.read(content_length))
        project = data.get('project')
        limit = data.get('limit', 50)

        history = ai.get_conversation_history(project, limit)

        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({
            'history': history,
            'count': len(history),
            'gguf_loaded': gguf_path is not None
        }).encode())

    def log_message(self, format, *args):
        pass  # Suppress logs for clean output

def run_server(port=8000, host='0.0.0.0'):
    Handler = AIHandler
    with socketserver.TCPServer((host, port), Handler) as httpd:
        print(f"🚀 Local AI Server running on http://{host}:{port}")
        if gguf_path:
            print(f"✅ .gguf upgrade: ACTIVE")
            print(f"   Location: {gguf_path}")
        else:
            print(f"ℹ️  .gguf upgrade: Not available (optional)")
        print("💬 Test with: POST /ai/chat with JSON {\"query\": \"your message\"}")
        print(f"✅ Zero dependencies, zero leakage, 100% local")
        httpd.serve_forever()

if __name__ == '__main__':
    run_server()
