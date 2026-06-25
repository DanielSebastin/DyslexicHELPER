"""Quick test script to verify Bedrock Nova Lite access."""

import json
import boto3


def test_bedrock():
    # Create Bedrock Runtime client (uses env vars for credentials)
    client = boto3.client("bedrock-runtime", region_name="us-east-1")

    # Nova Lite uses the Messages API format
    body = json.dumps({
        "messages": [
            {
                "role": "user",
                "content": [
                    {
                        "text": "Generate one short sentence about a cat. Output only the sentence, nothing else."
                    }
                ],
            }
        ],
        "inferenceConfig": {
            "max_new_tokens": 100,
            "temperature": 0.7,
            "top_p": 0.9,
        },
    })

    print("Calling Amazon Bedrock (Nova Lite)...")
    print(f"Model: amazon.nova-lite-v1:0")
    print(f"Region: us-east-1")
    print("-" * 50)

    try:
        response = client.invoke_model(
            modelId="amazon.nova-lite-v1:0",
            contentType="application/json",
            accept="application/json",
            body=body,
        )

        response_body = json.loads(response["body"].read())
        # Nova Lite Messages API response format
        output_text = response_body["output"]["message"]["content"][0]["text"]

        print(f"✅ SUCCESS!")
        print(f"Response: {output_text}")
        print("-" * 50)
        print("Bedrock Nova Lite is accessible and working.")
        print(f"\nFull response structure keys: {list(response_body.keys())}")

    except client.exceptions.AccessDeniedException as e:
        print(f"❌ ACCESS DENIED: {e}")
        print("\nYou need to enable Nova Lite model access:")
        print("1. Go to AWS Console → Bedrock → Model access")
        print("2. Request access to 'Amazon Nova Lite'")
        print("3. Wait for approval (usually instant)")

    except client.exceptions.ValidationException as e:
        print(f"❌ VALIDATION ERROR: {e}")
        print("\nResponse format issue. Check the body structure.")

    except KeyError as e:
        print(f"⚠️ Response parsed but unexpected structure: {e}")
        print(f"Full response: {json.dumps(response_body, indent=2)[:500]}")

    except Exception as e:
        print(f"❌ ERROR: {type(e).__name__}: {e}")


if __name__ == "__main__":
    test_bedrock()
