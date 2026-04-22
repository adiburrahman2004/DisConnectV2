import gradio as gr
import requests

API_URL = "http://127.0.0.1:8000"

# ----- Auth and profile -----

def login_user(username, password):
    response = requests.post(
        f"{API_URL}/auth/token",
        data={"username": username, "password": password},
    )
    if response.status_code == 200:
        body = response.json()
        token = body.get("access_token", "")
        user = body.get("user", {})
        role = "admin" if user.get("is_admin") == 1 else "user"
        title = f"# DisConnect Demo UI\n### Logged in as {user.get('username', 'unknown')} ({role})"
        return (
            token,
            role,
            "Login successful",
            title,
            gr.update(visible=True),
            gr.update(visible=True),
            gr.update(visible=True),
            gr.update(visible=True),
            gr.update(visible=True),
            gr.update(visible=True),
            gr.update(visible=(role == "admin")),
            gr.update(visible=(role == "admin")),
        )
    return (
        "",
        "guest",
        f"Login failed: {response.status_code} {response.text}",
        gr.update(value="# DisConnect Demo UI\n### Please Login or Register"),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
        gr.update(visible=False),
    )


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
    if response.status_code == 201:
        return "User created successfully"
    return f"Create failed: {response.status_code} {response.text}"


def get_profile(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/users/", headers=headers)
    return response.json() if response.status_code == 200 else {"error": response.text}


def update_phone(token, phone):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.put(f"{API_URL}/users/phoneNumber/{phone}", headers=headers)
    if response.status_code == 204:
        return "Phone updated"
    return f"Update failed: {response.status_code} {response.text}"


def change_password(token, current_password, new_password):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.put(
        f"{API_URL}/users/change-password",
        json={"password": current_password, "new_password": new_password},
        headers=headers,
    )
    if response.status_code == 204:
        return "Password changed"
    return f"Password change failed: {response.status_code} {response.text}"


# ----- Database feature calls -----

def get_destinations():
    response = requests.get(f"{API_URL}/destinations/")
    return response.json()


def get_wishlist(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/wishlist/", headers=headers)
    return response.json()


def add_wishlist(token, destination_id):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        f"{API_URL}/wishlist/{int(destination_id)}",
        headers=headers,
    )
    return response.json() if response.headers.get("content-type", "").startswith("application/json") else {"message": response.text}


def remove_wishlist(token, destination_id):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.delete(
        f"{API_URL}/wishlist/{int(destination_id)}",
        headers=headers,
    )
    return response.json() if response.headers.get("content-type", "").startswith("application/json") else {"message": response.text}


def get_travel_records(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/travel-records/", headers=headers)
    return response.json()


def get_trips():
    response = requests.get(f"{API_URL}/trips/")
    return response.json()


def get_badges():
    response = requests.get(f"{API_URL}/badges/")
    return response.json()


def get_earned_badges(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/badges/earned", headers=headers)
    return response.json()


def get_leaderboard():
    response = requests.get(f"{API_URL}/reports/leaderboard")
    return response.json()


def get_destination_popularity():
    response = requests.get(f"{API_URL}/reports/destination-popularity")
    return response.json()


def create_destination(token, name, region): # Removed record_id
    headers = {"Authorization": f"Bearer {token}"}
    # Using params=payload to match FastAPI's query parameter expectation
    payload = {"name": name, "region": region} 
    response = requests.post(f"{API_URL}/destinations/", params=payload, headers=headers)
    return response.json()


def create_group(token, group_name):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.post(
        f"{API_URL}/groups/",
        params={"group_name": group_name},
        headers=headers,
    )
    return response.json()


def get_group_members(token, group_id):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/groups/{int(group_id)}/members", headers=headers)
    return response.json()


def get_groups(token):
    headers = {"Authorization": f"Bearer {token}"}
    response = requests.get(f"{API_URL}/groups/", headers=headers)
    return response.json()


def join_group(token, group_id, paid_amount):
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    response = requests.post(
        f"{API_URL}/groups/{int(group_id)}/join",
        json={"paid_amount": float(paid_amount)},
        headers=headers,
    )
    return response.json()


# ----- Gradio UI -----

with gr.Blocks() as demo:
    token_state = gr.State("")
    user_role_state = gr.State("guest")
    page_header = gr.Markdown("# DisConnect Demo UI\n### Please Login or Register")

    with gr.Tab("Login / Register") as login_tab:
        with gr.Row():
            username = gr.Textbox(label="Username")
            password = gr.Textbox(label="Password", type="password")
        login_result = gr.Textbox(label="Login Result", interactive=False)
        login_btn = gr.Button("Login")

        with gr.Row():
            email = gr.Textbox(label="Email")
            new_username = gr.Textbox(label="New Username")
        with gr.Row():
            new_password = gr.Textbox(label="New Password", type="password")
            phone = gr.Textbox(label="Phone")
        gender = gr.Textbox(label="Gender")
        register_result = gr.Textbox(label="Register Result", interactive=False)
        register_btn = gr.Button("Register")
        register_btn.click(
            create_user,
            inputs=[email, new_username, new_password, phone, gender],
            outputs=register_result,
        )

    with gr.Tab("Profile", visible=False) as profile_tab:
        profile_data = gr.JSON(label="Profile Data")
        profile_btn = gr.Button("Load Profile")
        profile_btn.click(get_profile, inputs=[token_state], outputs=profile_data)

        update_phone_text = gr.Textbox(label="New Phone")
        phone_result = gr.Textbox(label="Phone Update Result", interactive=False)
        phone_btn = gr.Button("Update Phone")
        phone_btn.click(update_phone, inputs=[token_state, update_phone_text], outputs=phone_result)

        current_pw = gr.Textbox(label="Current Password", type="password")
        new_pw = gr.Textbox(label="New Password", type="password")
        password_result = gr.Textbox(label="Password Change Result", interactive=False)
        password_btn = gr.Button("Change Password")
        password_btn.click(
            change_password,
            inputs=[token_state, current_pw, new_pw],
            outputs=password_result,
        )

    with gr.Tab("Destinations", visible=False) as destinations_tab:
        destination_data = gr.JSON(label="Destination List")
        load_dest_btn = gr.Button("Load Destinations")
        load_dest_btn.click(get_destinations, inputs=None, outputs=destination_data)

        wish_id = gr.Number(label="Destination ID", value=1, precision=0)
        wish_add_result = gr.JSON(label="Add to Wishlist Result")
        wish_remove_result = gr.JSON(label="Remove from Wishlist Result")
        wish_add_btn = gr.Button("Add to Wishlist")
        wish_remove_btn = gr.Button("Remove from Wishlist")
        wish_add_btn.click(add_wishlist, inputs=[token_state, wish_id], outputs=wish_add_result)
        wish_remove_btn.click(remove_wishlist, inputs=[token_state, wish_id], outputs=wish_remove_result)

        wishlist_data = gr.JSON(label="My Wishlist")
        wishlist_btn = gr.Button("Load Wishlist")
        wishlist_btn.click(get_wishlist, inputs=[token_state], outputs=wishlist_data)

        with gr.Column(visible=False) as admin_destination_section:
                    admin_dest_label = gr.Markdown("### Admin: Add Destination")
                    destination_name = gr.Textbox(label="Destination Name")
                    destination_region = gr.Textbox(label="Destination Region")
                    # DELETE the destination_record = gr.Number(...) line entirely
                    
                    destination_add_result = gr.JSON(label="Add Destination Result")
                    destination_add_btn = gr.Button("Add Destination")
                    destination_add_btn.click(
                        create_destination,
                        inputs=[token_state, destination_name, destination_region], # Removed destination_record here
                        outputs=destination_add_result,
                    )

    with gr.Tab("Travel", visible=False) as travel_tab:
        travel_records = gr.JSON(label="My Travel Records")
        travel_btn = gr.Button("Load Travel Records")
        travel_btn.click(get_travel_records, inputs=[token_state], outputs=travel_records)

        trips_data = gr.JSON(label="Trips")
        trips_btn = gr.Button("Load Trips")
        trips_btn.click(get_trips, inputs=None, outputs=trips_data)

    with gr.Tab("Badges", visible=False) as badges_tab:
        badge_list = gr.JSON(label="All Badges")
        badge_btn = gr.Button("Load Badges")
        badge_btn.click(get_badges, inputs=None, outputs=badge_list)

        earned_badges = gr.JSON(label="My Earned Badges")
        earned_btn = gr.Button("Load Earned Badges")
        earned_btn.click(get_earned_badges, inputs=[token_state], outputs=earned_badges)

    with gr.Tab("Reports", visible=False) as reports_tab:
        leaderboard_data = gr.JSON(label="Leaderboard")
        leaderboard_btn = gr.Button("Load Leaderboard")
        leaderboard_btn.click(get_leaderboard, inputs=None, outputs=leaderboard_data)

        popularity_data = gr.JSON(label="Destination Popularity")
        popularity_btn = gr.Button("Load Destination Popularity")
        popularity_btn.click(get_destination_popularity, inputs=None, outputs=popularity_data)

    with gr.Tab("Groups", visible=False) as groups_tab:
        groups_list = gr.JSON(label="Available Groups")
        load_groups_btn = gr.Button("Load Groups")
        load_groups_btn.click(get_groups, inputs=[token_state], outputs=groups_list)

        with gr.Column(visible=False) as admin_group_section:
            admin_group_label = gr.Markdown("### Admin Group Management")
            new_group_name = gr.Textbox(label="New Group Name")
            create_group_result = gr.JSON(label="Create Group Result")
            create_group_btn = gr.Button("Create Group")
            create_group_btn.click(create_group, inputs=[token_state, new_group_name], outputs=create_group_result)

        group_id = gr.Number(label="Group ID", value=1, precision=0)
        group_members_data = gr.JSON(label="Group Members")
        group_members_btn = gr.Button("Load Group Members")
        group_members_btn.click(get_group_members, inputs=[token_state, group_id], outputs=group_members_data)

        paid_amount = gr.Number(label="Paid Amount", value=0.0)
        join_group_result = gr.JSON(label="Join Group Result")
        join_group_btn = gr.Button("Join Group")
        join_group_btn.click(join_group, inputs=[token_state, group_id, paid_amount], outputs=join_group_result)

    login_btn.click(
        login_user,
        inputs=[username, password],
        outputs=[
            token_state,
            user_role_state,
            login_result,
            page_header,
            profile_tab,
            destinations_tab,
            travel_tab,
            badges_tab,
            reports_tab,
            groups_tab,
            admin_group_section,
            admin_destination_section,
        ],
    )

    gr.Markdown("**Note:** Start FastAPI on port 8000, then run this frontend.")

if __name__ == "__main__":
    demo.launch()
