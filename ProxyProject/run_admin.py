import sys
import getpass
from src.api_main.AdminClient import AdminClient

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python admin.py <command> [value]")
        print("Example: python admin.py ADD_IP 1.2.3.4")
        sys.exit(1)
    else:
        command_name = sys.argv[1]
        payload = " ".join(sys.argv[2:])

        client = AdminClient()
        try:
            client.connect()

            admin_pass = getpass.getpass("Enter admin password: ")

            if client.authenticate(admin_pass):

                if command_name.upper() == "ADD_IP":
                    client.add_ip(payload)
                else:
                    print(f"Error: Unknown command '{command_name}'")

        except KeyboardInterrupt:
            print("\nForcibly canceled.")
        except Exception as e:
            print(f"An undetermined error occurred: {e}")
        finally:
            client.close()