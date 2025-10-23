import os
import shutil
import subprocess
import streamlit as st
from openai import OpenAI
import boto3

# -------------------
# Setup OpenAI client
# -------------------
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# Ensure Terraform path is accessible
TERRAFORM_PATH = shutil.which("terraform") or r"C:\ProgramData\chocolatey\lib\terraform\tools\terraform.exe"

# Directory to store generated Terraform files
os.makedirs("generated_iac", exist_ok=True)

def generate_terraform(prompt):
    """Use LLM to generate Terraform configuration code."""
    st.info("🔧 Generating Terraform configuration from AI...")
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": "You are an expert DevOps assistant that writes clean, valid Terraform code."},
            {"role": "user", "content": f"Write Terraform code to {prompt}. Only output valid HCL, no explanations."}
        ]
    )
    terraform_code = response.choices[0].message.content.strip()
    return terraform_code


def validate_terraform(filepath):
    """Validate Terraform format."""
    try:
        subprocess.run([TERRAFORM_PATH, "fmt", "-check", filepath], check=True, capture_output=True)
        st.success("✅ Terraform syntax is valid.")
        return True
    except subprocess.CalledProcessError as e:
        st.error(f"❌ Terraform validation failed:\n{e.stderr.decode()}")
        return False


def apply_terraform(directory):
    """Initialize and apply Terraform automatically."""
    try:
        subprocess.run([TERRAFORM_PATH, "init"], cwd=directory, check=True)
        subprocess.run([TERRAFORM_PATH, "apply", "-auto-approve"], cwd=directory, check=True)
        st.success("🚀 Terraform applied successfully.")
        return True
    except subprocess.CalledProcessError as e:
        st.error(f"❌ Terraform apply failed:\n{e.stderr.decode()}")
        return False


def get_ec2_public_ips():
    """List public IPs of running EC2 instances (optional)."""
    ec2 = boto3.client("ec2")
    instances = ec2.describe_instances(
        Filters=[{"Name": "instance-state-name", "Values": ["running"]}]
    )

    ips = []
    for reservation in instances["Reservations"]:
        for instance in reservation["Instances"]:
            if "PublicIpAddress" in instance:
                ips.append(instance["PublicIpAddress"])
    return ips


# -------------------
# Streamlit UI
# -------------------
st.title("🤖 AI-Powered Configuration & IaC Generator (POC)")
st.markdown("""
This proof of concept automatically generates, validates, and deploys Terraform code on AWS using AI.
""")

user_prompt = st.text_input("Describe the infrastructure you want to create:", 
                            "Create a c8gd.4xlarge EC2 instance with SSH access in us-east-1.")

if st.button("Generate & Deploy"):
    with st.spinner("Processing your request..."):
        terraform_code = generate_terraform(user_prompt)
        filename = f"generated_iac/{user_prompt[:25].replace(' ', '_')}.tf"

        with open(filename, "w") as f:
            f.write(terraform_code)

        st.code(terraform_code, language="hcl")

        if validate_terraform(filename):
            if apply_terraform("generated_iac"):
                ips = get_ec2_public_ips()
                if ips:
                    st.success(f"🌐 Instance public IP(s): {', '.join(ips)}")
                else:
                    st.warning("No public IPs found. Check AWS console for instance status.")
