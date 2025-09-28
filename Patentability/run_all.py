import subprocess
import time

# Start MCP server
print("🚀 Starting Patentability MCP server...")
subprocess.Popen(["python", "venv/ip_mcp_server.py"])

# Wait a bit so the server boots up
time.sleep(3)

# Start Streamlit frontend
print("🎨 Starting Patentability frontend UI...")
subprocess.run(["streamlit", "run", "venv/streamlit_ip_app.py", "--server.port", "8501"])
