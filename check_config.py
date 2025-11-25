#!/usr/bin/env python3
"""Check if all required configuration is set up correctly."""
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from app.config import settings
    
    print("=" * 60)
    print("🔍 Configuration Check")
    print("=" * 60)
    print()
    
    checks = {
        'OpenAI API Key': {
            'configured': bool(settings.openai_api_key and 
                            settings.openai_api_key != 'sk-your-openai-key-here' and
                            len(settings.openai_api_key) > 10),
            'required': True,
            'url': 'https://platform.openai.com/api-keys'
        },
        'SigNoz': {
            'configured': bool(settings.signoz_ingestion_key and 
                            settings.signoz_ingestion_key != 'your-signoz-ingestion-key-here'),
            'required': False,
            'url': 'https://signoz.io/cloud/'
        },
        'Datadog': {
            'configured': bool(settings.datadog_api_key and 
                            settings.datadog_api_key != 'your-datadog-api-key-here'),
            'required': False,
            'url': 'https://app.datadoghq.com/organization-settings/api-keys'
        },
        'Langfuse': {
            'configured': bool(settings.langfuse_secret_key and 
                            settings.langfuse_public_key and
                            settings.langfuse_secret_key != 'sk-lf-your-secret-key-here' and
                            settings.langfuse_public_key != 'pk-lf-your-public-key-here'),
            'required': False,
            'url': 'https://cloud.langfuse.com'
        },
        'Braintrust': {
            'configured': bool(settings.braintrust_api_key and 
                            settings.braintrust_api_key != 'sk-your-braintrust-api-key-here'),
            'required': False,
            'url': 'https://www.braintrust.dev'
        },
    }
    
    all_required_ok = True
    configured_count = 0
    
    for name, info in checks.items():
        status = '✅' if info['configured'] else '❌'
        required = ' (REQUIRED)' if info['required'] else ' (optional)'
        
        print(f"{status} {name}{required}")
        
        if info['configured']:
            configured_count += 1
        elif info['required']:
            all_required_ok = False
            print(f"   ⚠️  Get key from: {info['url']}")
    
    print()
    print("=" * 60)
    print(f"Summary: {configured_count}/{len(checks)} platforms configured")
    print("=" * 60)
    print()
    
    if not all_required_ok:
        print("❌ ERROR: Required configuration is missing!")
        print("   Please update your .env file with the required API keys.")
        sys.exit(1)
    elif configured_count == 0:
        print("⚠️  WARNING: No observability platforms configured!")
        print("   The app will run, but no observability data will be sent.")
        print("   Configure at least one platform to see data.")
    elif configured_count < len(checks):
        print(f"✅ Basic setup complete! {configured_count} platform(s) configured.")
        print("   You can add more platforms later by updating .env")
    else:
        print("🎉 Perfect! All platforms are configured!")
        print("   You're ready to run the application and see data everywhere!")
    
    print()
    print("Next steps:")
    print("  1. If needed, edit .env file with your API keys")
    print("  2. Run: uvicorn app.main:app --reload --port 8000")
    print("  3. Test: python3 test_app.py")
    print()
    
    sys.exit(0)
    
except Exception as e:
    print(f"❌ Error checking configuration: {e}")
    print()
    print("Make sure:")
    print("  1. .env file exists (copy from env.example)")
    print("  2. All dependencies are installed: pip install -r requirements.txt")
    sys.exit(1)

