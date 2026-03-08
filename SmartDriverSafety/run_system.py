import subprocess
import dashboard

# start monitoring system
subprocess.Popen(["python", "main.py"])

# start dashboard
dashboard.run()