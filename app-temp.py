import os
import streamlit as st
import subprocess
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

st.set_page_config(page_title="AI-Powered IaC Generator & Validator", layout="wide")

st.title("🤖 AI-Powered IaC Generator & Validator")
st.markdown("Generate and validate Terraform, Ansible, Docker, or Kubernetes configurations using AI.")

# --- INPUT ---
config_type = st.selectbox("Choose IaC Type:", ["Terraform", "Ansible", "Kubernetes", "Dockerfile"])
prompt = st.text_area("Describe your infrastructure setup:", height=150)

# --- FUNCTIONS ---
def generate_iac_code(config_type, prompt):
    system_prompt = f"You are an expert DevOps engineer. Generate clean, valid {config_type} code for this request."
    response = client.chat.completions.create(
        model="gpt-4o",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": prompt}
        ],
        temperature=0.3
    )
    return response.choices[0].message.content.strip()

def validate_terraform(filepath):
    """Run terraform fmt and validate commands."""
    try:
        subprocess.run(["terraform", "fmt", "-check", filepath], check=True, capture_output=True)
        result = subprocess.run(["terraform", "validate"], check=True, capture_output=True, text=True)
        return f"✅ Terraform validation passed!\n\n{result.stdout}"
    except subprocess.CalledProcessError as e:
        return f"❌ Terraform validation failed:\n{e.stderr}"

def validate_ansible(filepath):
    """Run ansible-lint (if available)."""
    try:
        result = subprocess.run(["ansible-lint", filepath], check=True, capture_output=True, text=True)
        return f"✅ Ansible lint passed!\n\n{result.stdout}"
    except subprocess.CalledProcessError as e:
        return f"❌ Ansible lint failed:\n{e.stderr}"

# --- MAIN LOGIC ---
if st.button("Generate & Validate IaC"):
    if not prompt.strip():
        st.warning("Please describe your infrastructure setup.")
    else:
        with st.spinner("Generating code using LLM..."):
            code = generate_iac_code(config_type, prompt)
            st.code(code, language="yaml" if config_type == "Kubernetes" else "hcl")

            os.makedirs("outputs", exist_ok=True)
            filename = f"outputs/{config_type.lower()}.txt"
            with open(filename, "w") as f:
                f.write(code)

        # --- VALIDATION ---
        with st.spinner(f"Validating {config_type} code..."):
            if config_type == "Terraform":
                result = validate_terraform(filename)
            elif config_type == "Ansible":
                result = validate_ansible(filename)
            else:
                result = f"⚙️ Validation for {config_type} not yet implemented."

            st.subheader("Validation Results:")
            st.text(result)

        # --- DOWNLOAD ---
        st.download_button("⬇️ Download Generated Code", data=code, file_name=f"{config_type.lower()}.txt")

st.markdown("---")
st.caption("Built with Streamlit + GPT + Terraform/Ansible Validation 🧠")
