import urllib.request
import urllib.parse
import hashlib
import json
import os
import shutil
import sys
from datetime import datetime

# Local Version
CURRENT_VERSION = "1.0.5"  # Version 1.0.5 after Scale & Versement updates
UPDATE_URL = "https://raw.githubusercontent.com/your-username/datly-updates/main/version.json" # Placeholder

def _parse_version(v):
    """Parse a version string into a tuple of ints for safe numeric comparison."""
    try:
        return tuple(int(x) for x in str(v).strip().lstrip("vV").split("."))
    except (ValueError, AttributeError):
        return (0,)

class UpdateManager:
    """Handles remote updates for the Datly Supermarket software."""
    
    def __init__(self, root_dir=None):
        if root_dir:
            self.root_dir = root_dir
        else:
            # Handle PyInstaller paths
            if getattr(sys, 'frozen', False):
                # When running as an EXE, root_dir should be where the EXE is,
                # NOT the temporary extraction folder (_MEIxxxx)
                self.root_dir = os.path.dirname(sys.executable)
            else:
                self.root_dir = os.path.dirname(os.path.abspath(__file__))
        
        self.pending_dir = os.path.join(self.root_dir, "pending_updates")
        if not os.path.exists(self.pending_dir):
            os.makedirs(self.pending_dir)

    def check_for_updates(self):
        """Checks if a new version is available online."""
        print(f"[UPDATER] Checking version. Current: {CURRENT_VERSION}")
        try:
            # We use a timeout to avoid blocking startup if internet is slow
            with urllib.request.urlopen(UPDATE_URL, timeout=5) as response:
                data = json.loads(response.read().decode())
                remote_version = data.get("version", "1.0.0")
                
                if _parse_version(remote_version) > _parse_version(CURRENT_VERSION):
                    print(f"[UPDATER] New version found: {remote_version}")
                    return data
                else:
                    print("[UPDATER] System is up to date.")
                    return None
        except Exception as e:
            print(f"[UPDATER] Check failed (Offline?): {e}")
            return None

    def download_update(self, update_info):
        """Downloads the files listed in the update manifest."""
        files = update_info.get("files", [])
        if not files:
            return False

        print(f"[UPDATER] Downloading {len(files)} files...")
        pending_real = os.path.realpath(self.pending_dir)
        success_count = 0
        for file_info in files:
            try:
                remote_path = file_info["url"]
                local_rel_path = file_info["path"]
                expected_sha256 = (file_info.get("sha256") or "").strip().lower()

                parsed = urllib.parse.urlparse(remote_path)
                if parsed.scheme != "https" or not parsed.netloc:
                    raise ValueError(f"Refusing non-HTTPS update URL: {remote_path}")

                if not expected_sha256 or len(expected_sha256) != 64:
                    raise ValueError(f"Missing or invalid sha256 digest for {local_rel_path}")

                # Prevent path traversal
                if os.path.isabs(local_rel_path) or ".." in local_rel_path.replace("\\", "/").split("/"):
                    raise ValueError(f"Unsafe update path rejected: {local_rel_path}")

                full_local_path = os.path.join(self.pending_dir, local_rel_path)
                target_real = os.path.realpath(full_local_path)
                if not (target_real == pending_real or target_real.startswith(pending_real + os.sep)):
                    raise ValueError(f"Path traversal blocked: {local_rel_path}")
                
                # Create subdirs if needed
                os.makedirs(os.path.dirname(full_local_path), exist_ok=True)

                tmp_path = full_local_path + ".tmp"
                hasher = hashlib.sha256()
                with urllib.request.urlopen(remote_path, timeout=30) as response, open(tmp_path, 'wb') as out_file:
                    while True:
                        chunk = response.read(65536)
                        if not chunk:
                            break
                        hasher.update(chunk)
                        out_file.write(chunk)

                actual_sha256 = hasher.hexdigest().lower()
                if actual_sha256 != expected_sha256:
                    try:
                        os.remove(tmp_path)
                    except OSError:
                        pass
                    raise ValueError(f"SHA256 mismatch for {local_rel_path}")

                os.replace(tmp_path, full_local_path)
                print(f"  - Downloaded: {local_rel_path}")
                success_count += 1
            except Exception as e:
                print(f"  - Error downloading {file_info.get('path', 'unknown')}: {e}")

        return success_count == len(files)

    def apply_pending_updates(self):
        """Moves files from pending_updates to the root directory."""
        if not os.path.exists(self.pending_dir) or not os.listdir(self.pending_dir):
            return

        print("[UPDATER] Applying patches...")
        root_real = os.path.realpath(self.root_dir)
        for root, dirs, files in os.walk(self.pending_dir):
            for file in files:
                src_path = os.path.join(root, file)
                # Calculate relative path from pending_dir
                rel_path = os.path.relpath(src_path, self.pending_dir)
                dest_path = os.path.join(self.root_dir, rel_path)
                dest_real = os.path.realpath(dest_path)
                if not (dest_real == root_real or dest_real.startswith(root_real + os.sep)):
                    print(f"  - Blocked unsafe update destination: {rel_path}")
                    continue
                
                # Create dest dir if needed
                os.makedirs(os.path.dirname(dest_path), exist_ok=True)
                
                # Backup existing file
                if os.path.exists(dest_path):
                    backup_path = dest_path + ".bak"
                    shutil.move(dest_path, backup_path)
                
                # Move new file
                shutil.move(src_path, dest_path)
                print(f"  - Updated: {rel_path}")

        # Clean up
        shutil.rmtree(self.pending_dir)
        os.makedirs(self.pending_dir)
        print("[UPDATER] Update successful. System must restart to apply some changes.")

if __name__ == "__main__":
    # Integration test / CLI usage
    mgr = UpdateManager()
    # 1. Apply any updates downloaded in a previous session
    mgr.apply_pending_updates()
    
    # 2. Check for new ones (this would be called at startup)
    # update = mgr.check_for_updates()
    # if update:
    #     mgr.download_update(update)
