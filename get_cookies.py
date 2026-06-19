#!/usr/bin/env python3
"""
Python script to use sap-http-session-initializer to find certificates and get cookies.

This script:
1. Lists available certificates
2. Finds a certificate by subject
3. Makes an HTTP request using the certificate to get cookies
"""

import subprocess
import json
import sys
from typing import List, Dict, Any
import argparse


class SapCliAuthPlugin:
    """Wrapper for sap-http-session-initializer binary."""

    def __init__(self, binary_path: str = "sap-http-session-initializer.exe"):
        self.binary_path = binary_path

    def list_certificates(self) -> List[str]:
        """List all certificates in the Windows store."""
        try:
            result = subprocess.run(
                [self.binary_path, "list-my-certs"],
                capture_output=True,
                text=True,
                check=True
            )
            # Parse output - each line is a certificate subject
            certificates = [
                line.strip()
                for line in result.stdout.strip().split('\n')
                if line.strip()
            ]
            return certificates
        except subprocess.CalledProcessError as e:
            print(f"Error listing certificates: {e}")
            print(f"stderr: {e.stderr}")
            return []

    def find_certificate(self, subject: str) -> bool:
        """Find a certificate by subject."""
        try:
            result = subprocess.run(
                [self.binary_path, "find-my-certs", subject],
                capture_output=True,
                text=True,
                check=True
            )
            print(result.stdout)
            return True
        except subprocess.CalledProcessError as e:
            print(f"Error finding certificate: {e}")
            print(f"stderr: {e.stderr}")
            return False

    def get_cookies(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Get cookies using the certificate."""
        try:
            # Convert request data to JSON and send to stdin
            input_json = json.dumps(request_data)
            
            result = subprocess.run(
                [self.binary_path],
                input=input_json,
                capture_output=True,
                text=True,
                check=True
            )
            
            # Parse the JSON response containing cookies
            response = json.loads(result.stdout)
            return response
        except subprocess.CalledProcessError as e:
            print(f"Error getting cookies: {e}")
            print(f"stderr: {e.stderr}")
            return {"error": str(e)}
        except json.JSONDecodeError as e:
            print(f"Error parsing response: {e}")
            print(f"stdout: {result.stdout}")
            return {"error": f"Failed to parse response: {e}"}


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Get cookies using sap-http-session-initializer with a Windows certificate"
    )
    
    # Connection parameters
    parser.add_argument("--host", required=True, help="ABAP system hostname (e.g., cool-dev-abap.example.org)")
    parser.add_argument("--port", required=True, help="ABAP system port (e.g., 50001)")
    parser.add_argument("--client", default="100", help="SAP client (default: 100)")
    parser.add_argument("--protocol", default="https", choices=["http", "https"], help="Protocol (default: https)")
    parser.add_argument("--path", default="/", help="SAP path (default: /)")
    parser.add_argument("--type", default="rest", choices=["adt", "rest"], help="Request type: adt or rest (default: rest)")
    
    # Authentication
    parser.add_argument("--cert-subject", help="Certificate subject (if not provided, uses first found)")
    parser.add_argument("--auth", default="", help="Authorization header value")
    parser.add_argument("--verify-ssl", action="store_true", default=True, help="Verify SSL certificate (default: True)")
    
    # Binary path
    parser.add_argument("--binary", default="sap-http-session-initializer.exe", 
                       help="Path to sap-http-session-initializer.exe (default: sap-http-session-initializer.exe)")
    
    return parser.parse_args()


def main():
    """Example usage of the SapCliAuthPlugin."""
    args = parse_args()
    
    plugin = SapCliAuthPlugin(args.binary)

    print("=== Listing certificates ===")
    certificates = plugin.list_certificates()
    for cert in certificates:
        print(f"  - {cert}")

    if not certificates:
        print("No certificates found!")
        return

    print("\n=== Finding certificate ===")
    # Use specified certificate or first found
    subject = args.cert_subject if args.cert_subject else certificates[0]
    found = plugin.find_certificate(subject)
    
    if not found:
        print("Could not find certificate!")
        return

    print("\n=== Getting cookies ===")
    # Build request data from command-line arguments
    request_data = {
        "connection": {
            "proto": args.protocol,
            "ashost": args.host,
            "port": args.port,
            "client": args.client,
            "type": args.type,
            "path": args.path,
            "verify": args.verify_ssl
        },
        "parameters": {
            "cert_subject": subject
        }
    }
    
    if args.auth:
        request_data["parameters"]["auth"] = args.auth

    response = plugin.get_cookies(request_data)
    
    if "error" in response:
        print(f"Failed: {response['error']}")
        return

    print("\n=== Cookies obtained ===")
    print(json.dumps(response, indent=2))

    # Extract cookies for sapcli
    if "content" in response and "cookies" in response["content"]:
        cookies = response["content"]["cookies"]
        print(f"\nFound {len(cookies)} cookies:")
        for cookie in cookies:
            print(f"  - {cookie['name']} = {cookie['value']}")


if __name__ == "__main__":
    main()