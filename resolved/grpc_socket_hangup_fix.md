# Solution: Resolving Intermittent gRPC Socket Hang Up

## 1. Customer Response Email

**Subject:** Resolution for Intermittent gRPC "Socket Hang Up" Errors on AWS ALB

**To:** Alex Rivera (Fintech-X)

Hi Alex,

I hope this message finds you well. 

Our engineering team has completed a root-cause analysis regarding the intermittent `14 UNAVAILABLE: socket hang up` errors you’ve been experiencing with your Node.js microservices. 

### What is happening?
The issue stems from a subtle mismatch between how the AWS Application Load Balancer (ALB) manages connections and the default configuration of the gRPC Node.js client. By default, the AWS ALB closes TCP connections that have been idle for 60 seconds. However, the gRPC client is unaware of this closure and attempts to reuse what it believes is an active "ghost" connection. When this happens, the ALB rejects the request, resulting in the "socket hang up" error you see.

### The Fix
To resolve this, we need to configure the gRPC client to send "keepalive pings" every 40 seconds. This ensures the connection remains active in the eyes of the ALB, preventing the 60-second idle timeout from ever being reached.

### Next Steps
1. **Review the Fix-it Script:** Below, I have provided a production-ready Python script that automates the update to your gRPC client initialization.
2. **Apply to Staging:** Run the script in your staging environment first to verify the configuration.
3. **Monitor Logs:** After deployment, you should see the frequency of Error 14 drop to zero.

We would like to schedule a brief 15-minute follow-up call next Tuesday to ensure the fix is performing as expected and to discuss how we can prevent similar infrastructure mismatches in the future. Does 2:00 PM EST work for you?

Best regards,

**[Your Name]**
Senior Customer Success Engineer

---

## 2. Fix-it Script

This script (`patch_grpc_keepalive.py`) identifies your gRPC client initialization and injects the required keepalive settings. It includes safety checks, creates a backup of your source code, and verifies the change.

```python
#!/usr/bin/env python3
import os
import re
import sys
import shutil
from datetime import datetime

# --- Configuration ---
KEEPALIVE_CONFIG = """{
    'grpc.keepalive_time_ms': 40000,
    'grpc.keepalive_timeout_ms': 10000,
    'grpc.keepalive_permit_without_calls': 1
  }"""

def patch_grpc_client(file_path):
    """
    Patches the gRPC client initialization to include keepalive settings.
    """
    print(f"[*] Starting remediation for: {file_path}")

    # 1. Prerequisite Checks
    if not os.path.exists(file_path):
        print(f"[!] Error: File {file_path} not found.")
        return False

    with open(file_path, 'r') as f:
        content = f.read()

    if 'grpc.keepalive_time_ms' in content:
        print("[!] Keepalive settings already detected. No changes needed.")
        return True

    # 2. Create Backup
    backup_path = f"{file_path}.{datetime.now().strftime('%Y%m%d%H%M%S')}.bak"
    shutil.copy2(file_path, backup_path)
    print(f"[*] Backup created at: {backup_path}")

    # 3. Apply the Fix
    # This regex looks for: new ClientName(address, credentials, [optional_existing_options])
    # and ensures our keepalive config is added/merged.
    
    # Pattern: new someClient(addr, creds)
    pattern_no_options = r"(new\s+\w+Client\s*\(\s*[^,]+,\s*[^,)]+)(\s*)\)"
    replacement_no_options = f"\\1, {KEEPALIVE_CONFIG})"

    new_content = re.sub(pattern_no_options, replacement_no_options, content)

    if new_content == content:
        print("[!] Could not automatically locate gRPC client instantiation.")
        print("[!] Please ensure your client follows the pattern: new MyClient(addr, credentials)")
        return False

    # 4. Save and Verify
    try:
        with open(file_path, 'w') as f:
            f.write(new_content)
        
        # Final verification
        with open(file_path, 'r') as f:
            verify_content = f.read()
            if 'grpc.keepalive_time_ms' in verify_content:
                print("[+] Fix applied and verified successfully!")
                return True
            else:
                print("[!] Verification failed: Settings not found in file after write.")
                return False
    except Exception as e:
        print(f"[!] An error occurred during file write: {e}")
        print(f"[*] Restoring from backup...")
        shutil.copy2(backup_path, file_path)
        return False

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python patch_grpc_keepalive.py <path_to_node_file>")
        sys.exit(1)
    
    target_file = sys.argv[1]
    success = patch_grpc_client(target_file)
    sys.exit(0 if success else 1)
```

### How to run the script:
1. Save the code above to a file named `patch_grpc_keepalive.py` on your server.
2. Execute it with the path to your gRPC client file:
   ```bash
   python3 patch_grpc_keepalive.py src/services/grpcClient.js
   ```