import os
import re
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

class SecureHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        
        # Simple ping utility endpoint
        if parsed_path.path == '/ping':
            query = parse_qs(parsed_path.query)
            target = query.get('target', [''])[0]
            
            if target:
                # MITIGATION 1: Strict Input Validation (Allowlist Approach)
                # We enforce that the target can only contain alphanumeric characters, dots, or hyphens.
                # This drops any shell operators like & | ; $ ` 
                if not re.match(r"^[a-zA-Z0-9.-]+$", target):
                    self.send_response(400)
                    self.send_header('Content-Type', 'text/plain')
                    self.end_headers()
                    self.wfile.write(b"Error: Invalid target format. Suspicious characters blocked.")
                    return

                try:
                    # MITIGATION 2: Safe Execution (shell=False)
                    # Instead of a string, we pass the command and its arguments as a list.
                    # This guarantees the OS will NOT pass the arguments through a command shell (cmd.exe or /bin/sh)
                    result = subprocess.run(
                        ['ping', '-n', '1', target],
                        capture_output=True,
                        text=True,
                        timeout=5 # Defense-in-depth: Prevent infinite hanging
                    )
                    
                    self.send_response(200)
                    self.send_header('Content-Type', 'text/plain')
                    self.end_headers()
                    
                    output = result.stdout if result.returncode == 0 else result.stderr
                    self.wfile.write(f"Secure Ping Results for {target}:\n\n{output}".encode('utf-8'))
                    
                except Exception as e:
                    self.send_response(500)
                    self.end_headers()
                    self.wfile.write(b"Internal execution error occurred.")
            else:
                self.send_response(400)
                self.send_header('Content-Type', 'text/plain')
                self.end_headers()
                self.wfile.write(b"Error: Please provide a 'target' parameter (e.g., /ping?target=127.0.0.1)")
                
        else:
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"Not Found. Try /ping")

if __name__ == '__main__':
    server_address = ('', 8080)
    httpd = HTTPServer(server_address, SecureHandler)
    print("STATUS: SECURE server running on port 8080...")
    print("Command injection vulnerability has been mitigated.")
    httpd.serve_forever()
