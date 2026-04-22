import gradio as gr
import requests

API_URL = "http://127.0.0.1:8000"

def login_user(username, password):
    response = requests.post(
        f"{API_URL}/auth/token",
        data={"username": username, "password": password},
    )
    if response.status_code == 200:
        token = response.json()["access_token"]
        return token, "Login successful"
    return "", f"Login failed: {response.status_code} {response.text}"

def create_user(email, username, password, phone, gender):
    payload = {
        "email": email,
        "username": username,
        "password": password,
        "phone_number": phone,
        "gender": gender,
        "is_admin": 0,
    }
    response = requests.post(f"{API_URL}/auth/", json=payload)
    return response.text if response.status_code != 201 else "User created successfully"

def get_all_users():
    response = requests.get(f"{API_URL}/users/all")
    return response.json() if response.status_code == 200 else {"error": response.text}

def get_profile(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/users/", headers=headers)
    return response.json() if response.status_code == 200 else {"error": response.text}

def change_password(token, current_password, new_password):
    headers = {"Authorization": f"Bearer {token}"}
    payload = {"password": current_password, "new_password": new_password}
    response = requests.put(f"{API_URL}/users/change-password", json=payload, headers=headers)
    return "Password changed" if response.status_code == 204 else response.text

def update_phone(token, new_phone):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.put(f"{API_URL}/users/phoneNumber/{new_phone}", headers=headers)
    return "Phone updated" if response.status_code == 204 else response.text

def create_group(token, group_name):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(f"{API_URL}/groups/", params={"group_name": group_name}, headers=headers)
    return response.json() if response.status_code == 201 else {"error": response.text}

def get_group_members(token, group_id):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/groups/{group_id}/members", headers=headers)
    return response.json() if response.status_code == 200 else {"error": response.text}

with gr.Blocks() as app:
    token_state = gr.State("")
    gr.Markdown("# DisConnect Test UI")

    with gr.Tab("Login / User"):
        username = gr.Textbox(label="Username")
        password = gr.Textbox(label="Password", type="password")
        login_output = gr.Textbox(label="Result", interactive=False)
        login_btn = gr.Button("Login")
        login_btn.click(login_user, inputs=[username, password], outputs=[token_state, login_output])

        email = gr.Textbox(label="Email")
        new_username = gr.Textbox(label="New Username")
        new_password = gr.Textbox(label="New Password", type="password")
        phone = gr.Textbox(label="Phone")
        gender = gr.Textbox(label="Gender")
        create_user_btn = gr.Button("Create User")
        create_user_output = gr.Textbox(label="Create user result", interactive=False)
        create_user_btn.click(create_user, inputs=[email, new_username, new_password, phone, gender], outputs=create_user_output)

    with gr.Tab("Profile / Account"):
        profile_output = gr.JSON(label="Profile")
        profile_btn = gr.Button("Get Profile")
        profile_btn.click(get_profile, inputs=[token_state], outputs=profile_output)

        current_pw = gr.Textbox(label="Current Password", type="password")
        new_pw = gr.Textbox(label="New Password", type="password")
        change_pw_btn = gr.Button("Change Password")
        change_pw_out = gr.Textbox(label="Change password result", interactive=False)
        change_pw_btn.click(change_password, inputs=[token_state, current_pw, new_pw], outputs=change_pw_out)

        new_phone = gr.Textbox(label="New Phone")
        phone_btn = gr.Button("Update Phone")
        phone_out = gr.Textbox(label="Update phone result", interactive=False)
        phone_btn.click(update_phone, inputs=[token_state, new_phone], outputs=phone_out)

    with gr.Tab("Users & Groups"):
        users_out = gr.JSON(label="All users")
        users_btn = gr.Button("Load All Users")
        users_btn.click(get_all_users, inputs=None, outputs=users_out)

        group_name = gr.Textbox(label="Group Name")
        create_group_btn = gr.Button("Create Group")
        create_group_out = gr.JSON(label="Create group result")
        create_group_btn.click(create_group, inputs=[token_state, group_name], outputs=create_group_out)

        group_id = gr.Number(label="Group ID", precision=0)
        members_out = gr.JSON(label="Group members")
        members_btn = gr.Button("Load Group Members")
        members_btn.click(get_group_members, inputs=[token_state, group_id], outputs=members_out)

    gr.Markdown("**Note:** Run your FastAPI backend on port 8000 first.")

if __name__ == "__main__":
    app.launch()