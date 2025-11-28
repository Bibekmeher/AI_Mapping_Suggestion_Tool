"""
SAP CPI Message Mapping AI - FREE GPT VERSION
NO API KEY REQUIRED - Uses free Hugging Face models
"""

import os
import json
from src.mapping_ai import SAPCPIMappingAI

def main():
    print("="*80)
    print("SAP CPI MESSAGE MAPPING AI")
    print("FREE GPT Version - No API Key Required!")
    print("="*80)
    print()
    
    # Choose your model:
    # - "distilgpt2" (fastest, smallest - 250MB)
    # - "gpt2" (good balance - 500MB)
    # - "gpt2-medium" (better quality - 1.5GB)
    # - "microsoft/phi-2" (BEST quality - 5GB) ⭐ RECOMMENDED
    
    print("Initializing AI model...")
    print()
    
    # Initialize with Phi-2 (best quality) or distilgpt2 (fastest)
    mapper = SAPCPIMappingAI(model_name="microsoft/phi-2")  # Change to "distilgpt2" for faster/smaller
    
    print()
    
    # Example payloads
    input_payload = """{
  "SalesOrder": {
    "OrderID": "SO-1001",
    "OrderDate": "2024-02-10T09:15:00Z",
    "Customer": {
      "CustomerID": "CUST-001",
      "FirstName": "Alice",
      "LastName": "Brown"
    },
    "Items": [
      {
        "ProductCode": "PRD-01",
        "Description": "Laptop Bag",
        "Quantity": 1,
        "UnitPrice": 49.99
      }
    ],
    "TotalAmount": 49.99
  }
}

"""

    output_payload = """{
  "Order": {
    "OrderNumber": "SO-1001",
    "CreationDate": "2024-02-10",
    "CreationTime": "09:15:00",
    "CustomerInfo": {
      "ID": "CUST-001",
      "FullName": "Alice Brown"
    },
    "LineItems": [
      {
        "Position": "10",
        "Material": "PRD-01",
        "MaterialDescription": "Laptop Bag",
        "OrderQuantity": 1,
        "NetPrice": 49.99
      }
    ],
    "TotalAmount": 49.99
  }
}
"""

    print("="*80)
    print("GENERATING MAPPING SUGGESTIONS...")
    print("="*80)
    print()
    
    try:
        # Generate mapping
        result = mapper.generate_mapping(input_payload, output_payload)
        
        # Display results
        print()
        print("="*80)
        print("MAPPING SUGGESTIONS:")
        print("="*80)
        print()
        print(result['mapping_suggestion'])
        print()
        print("="*80)
        print(f"✓ Input fields detected: {len(result['input_fields'])}")
        print(f"✓ Output fields detected: {len(result['output_fields'])}")
        print(f"✓ Method: {result['model_used']}")
        print("="*80)
        
        # Export to file
        output_file = 'output/mapping_suggestion.txt'
        os.makedirs('output', exist_ok=True)
        mapper.export_mapping(result, output_file)
        print(f"\n✓ Mapping exported to '{output_file}'")
        
        # Also save as JSON
        json_file = 'output/mapping_suggestion.json'
        with open(json_file, 'w') as f:
            json.dump({
                'input_fields': result['input_fields'],
                'output_fields': result['output_fields'],
                'mapping_suggestion': result['mapping_suggestion'],
                'model_used': result['model_used']
            }, f, indent=2)
        print(f"✓ JSON output saved to '{json_file}'")
        
        print("\n" + "="*80)
        print("SUCCESS! ✅")
        print("="*80)
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return 1
    
    return 0

if __name__ == "__main__":
    exit(main())