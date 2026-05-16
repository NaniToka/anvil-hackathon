# Resolution: OAuth2 Middleware `TypeError` After Python 3.13 Upgrade

## 1. Customer Response Email

**Subject:** Resolution for OAuth2 Middleware Error - [P1 Ticket Remediation]

Dear Acme Corp Team,

I am writing to provide a resolution for the `TypeError: decode() got an unexpected keyword argument 'algorithms'` issue you encountered in your OAuth2 middleware following the upgrade to Python 3.13.1.

### Root Cause Analysis
Our investigation identified two primary factors causing this failure:
1. **Package Naming Conflict:** The error message you're seeing is a signature of the `jwt` package being installed instead of the `PyJWT` package. While they share a similar namespace, the `jwt` package does not support the `algorithms` argument in its `decode` function.
2. **Python 3.13 Incompatibility:** Your previous version of `PyJWT` (1.7.1) relies on deprecated Python internals (`inspect.getargspec`) that were removed in Python 3.11. This prevents the older version from running on your new Python 3.13 environment.

### Remediation Steps
To resolve this, you need to purge the conflicting packages and install the modern, compatible version of `PyJWT` (2.x). 

1. **Clean Environment:** Uninstall any existing `jwt` or `PyJWT` packages.
2. **Update Dependencies:** Install `PyJWT` version 2.10.1.
3. **Code Verification:** Ensure your call to `jwt.decode()` in `auth/middleware.py` includes the `algorithms` parameter (e.g., `algorithms=["HS256"]`), as this is now mandatory for security in version 2.x.

Below, we have provided a production-ready script to automate this remediation safely.

### Follow-up
We would like to schedule a 15-minute sync tomorrow to ensure your production environment is stable and to discuss strategies for preventing dependency shadowing in future Docker builds. Please let us know if 2:00 PM UTC works for your team.

Best regards,

Customer Success Engineering Team

---

## 2. Fix-it Script

Save the following script as `fix_jwt_issue.sh` and execute it with `bash fix_jwt_issue.sh`.

```bash
#!/bin/bash

# fix_jwt_issue.sh
# Resolves package conflict between 'jwt' and 'PyJWT' and upgrades to compatible version.

set -e # Exit on error

TARGET_VERSION="2.10.1"
REQ_FILE="requirements.txt"
BACKUP_DIR="./backups_$(date +%Y%m%d_%H%M%S)"

echo "[1/5] Checking prerequisites..."
if ! command -v pip &> /dev/null; then
    echo "Error: pip is not installed or not in PATH."
    exit 1
fi

echo "[2/5] Creating backups..."
mkdir -p "$BACKUP_DIR"
if [ -f "$REQ_FILE" ]; then
    cp "$REQ_FILE" "$BACKUP_DIR/requirements.txt.bak"
    echo "Backed up $REQ_FILE to $BACKUP_DIR"
else
    echo "Warning: $REQ_FILE not found. Skipping backup."
fi

echo "[3/5] Cleaning environment (uninstalling conflicting packages)..."
# We uninstall both to ensure a clean state regardless of which was present
pip uninstall -y jwt PyJWT &> /dev/null || true

echo "[4/5] Installing PyJWT $TARGET_VERSION..."
pip install "PyJWT==$TARGET_VERSION"

# Update requirements.txt if it exists
if [ -f "$REQ_FILE" ]; then
    # Remove any existing jwt or PyJWT lines and append the correct one
    sed -i '/^jwt==/d' "$REQ_FILE"
    sed -i '/^PyJWT==/d' "$REQ_FILE"
    echo "PyJWT==$TARGET_VERSION" >> "$REQ_FILE"
    echo "Updated $REQ_FILE"
fi

echo "[5/5] Verifying fix..."
# Run a small python snippet to verify the correct library is loaded and working
python3 <<EOF
import jwt
try:
    # PyJWT 2.x will have a version attribute and the decode function exists
    print(f'Successfully imported PyJWT version: {jwt.__version__}')
    assert jwt.__version__ == "$TARGET_VERSION"
    print('Verification successful: PyJWT is correctly installed.')
except AttributeError:
    print('Error: The wrong "jwt" library is still being loaded.')
    exit(1)
except Exception as e:
    print(f'Verification failed with error: {e}')
    exit(1)
EOF

echo "------------------------------------------------------------"
echo "REMEDIATION COMPLETE"
echo "Action Required: Ensure 'auth/middleware.py' passes 'algorithms'"
echo "Example: jwt.decode(token, key, algorithms=['HS256'])"
echo "------------------------------------------------------------"
```