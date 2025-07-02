#!/usr/bin/env python3
"""
Text-to-MQL Demo - Main Entry Point
==================================
This script serves as the main entry point for the text-to-MQL demonstration.
The functionality has been separated into dedicated scripts for better modularity:

- setup_data.py: Data injection and database setup
- test_queries.py: Natural language query testing
"""

import os
import sys

def main():
    """Main function to guide users to the appropriate scripts."""
    print("🎯 Text-to-MQL Demo System")
    print("=" * 40)
    print()
    print("Welcome! The demo functionality has been separated for better organization:")
    print()
    
    print("📊 Data Setup:")
    print("   python setup_data.py setup     # Import bank failures data")
    print("   python setup_data.py status    # Check current data status")
    print("   python setup_data.py clear     # Clear all data")
    print()
    
    print("🧪 Query Testing:")
    print("   python test_queries.py all         # Run all automated tests")
    print("   python test_queries.py interactive # Chat with your data")
    print("   python test_queries.py basic       # Basic workflow tests")
    print("   python test_queries.py advanced    # Advanced query tests")
    print()
    
    print("🚀 Quick Start:")
    print("   1. python setup_data.py setup      # Set up data first")
    print("   2. python test_queries.py all      # Run all tests")
    print("   3. python test_queries.py interactive  # Try your own queries")
    print()
    
    if len(sys.argv) > 1:
        command = sys.argv[1].lower()
        
        if command == 'setup':
            print("🔄 Redirecting to data setup...")
            os.system("python setup_data.py setup")
        elif command == 'test':
            print("🔄 Redirecting to query testing...")
            os.system("python test_queries.py all")
        elif command == 'interactive':
            print("🔄 Redirecting to interactive mode...")
            os.system("python test_queries.py interactive")
        elif command in ['--help', '-h', 'help']:
            print("💡 For detailed help:")
            print("   python setup_data.py --help")
            print("   python test_queries.py --help")
        else:
            print(f"❌ Unknown command: {command}")
            print("Use one of the commands shown above.")
    else:
        print("💡 Choose a command from above, or:")
        print("   python demo.py setup       # Quick setup")
        print("   python demo.py test        # Quick test")
        print("   python demo.py interactive # Quick interactive mode")


if __name__ == "__main__":
    main() 