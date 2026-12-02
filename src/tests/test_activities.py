"""Tests for Mergington High School API endpoints

Tests follow the AAA (Arrange-Act-Assert) pattern for clarity and consistency.
"""

import pytest


class TestGetActivities:
    """Tests for GET /activities endpoint"""

    def test_get_activities_returns_all_activities(self, client):
        """Test that GET /activities returns all available activities"""
        # Arrange
        # (no additional setup needed; activities are loaded via fixture)

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, dict)
        assert len(data) == 9
        assert "Chess Club" in data
        assert "Programming Class" in data

    def test_get_activities_returns_activity_details(self, client):
        """Test that GET /activities includes all required fields for each activity"""
        # Arrange
        # (no additional setup needed)

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        chess_club = data["Chess Club"]
        
        assert "description" in chess_club
        assert "schedule" in chess_club
        assert "max_participants" in chess_club
        assert "participants" in chess_club
        assert isinstance(chess_club["participants"], list)

    def test_get_activities_includes_initial_participants(self, client):
        """Test that GET /activities returns initial participant lists"""
        # Arrange
        # (Chess Club starts with 2 participants)

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        chess_participants = data["Chess Club"]["participants"]
        assert len(chess_participants) == 2
        assert "michael@mergington.edu" in chess_participants
        assert "daniel@mergington.edu" in chess_participants

    def test_get_activities_some_activities_start_empty(self, client):
        """Test that some activities start with no participants"""
        # Arrange
        # (Soccer Team and Basketball Team start empty)

        # Act
        response = client.get("/activities")

        # Assert
        assert response.status_code == 200
        data = response.json()
        assert len(data["Soccer Team"]["participants"]) == 0
        assert len(data["Basketball Team"]["participants"]) == 0


class TestSignupForActivity:
    """Tests for POST /activities/{activity_name}/signup endpoint"""

    def test_signup_for_activity_success(self, client):
        """Test successful signup for an activity with available spots"""
        # Arrange
        activity_name = "Soccer Team"
        email = "alice@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["message"] == f"Signed up {email} for {activity_name}"

    def test_signup_adds_participant_to_activity(self, client):
        """Test that signup actually adds the participant to the activity"""
        # Arrange
        activity_name = "Soccer Team"
        email = "alice@mergington.edu"

        # Act
        client.post(f"/activities/{activity_name}/signup", params={"email": email})
        response = client.get("/activities")

        # Assert
        participants = response.json()[activity_name]["participants"]
        assert email in participants
        assert len(participants) == 1

    def test_signup_multiple_participants_to_same_activity(self, client):
        """Test that multiple participants can sign up for the same activity"""
        # Arrange
        activity_name = "Soccer Team"
        email1 = "alice@mergington.edu"
        email2 = "bob@mergington.edu"

        # Act
        client.post(f"/activities/{activity_name}/signup", params={"email": email1})
        client.post(f"/activities/{activity_name}/signup", params={"email": email2})
        response = client.get("/activities")

        # Assert
        participants = response.json()[activity_name]["participants"]
        assert len(participants) == 2
        assert email1 in participants
        assert email2 in participants

    def test_signup_to_nonexistent_activity_returns_404(self, client):
        """Test that signup to a non-existent activity returns 404"""
        # Arrange
        activity_name = "Nonexistent Club"
        email = "alice@mergington.edu"

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Activity not found"

    def test_signup_duplicate_email_returns_400(self, client):
        """Test that signing up with an already registered email returns 400"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"  # Already signed up

        # Act
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 400
        assert response.json()["detail"] == "Student already signed up for this activity"

    def test_signup_does_not_allow_duplicate_signups(self, client):
        """Test that attempting to sign up twice prevents the second signup"""
        # Arrange
        activity_name = "Soccer Team"
        email = "alice@mergington.edu"

        # Act
        client.post(f"/activities/{activity_name}/signup", params={"email": email})
        response = client.post(
            f"/activities/{activity_name}/signup",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 400
        # Verify participant list still has only one entry
        activities_response = client.get("/activities")
        participants = activities_response.json()[activity_name]["participants"]
        assert len(participants) == 1

    def test_signup_to_different_activities_allowed(self, client):
        """Test that a student can sign up for multiple different activities"""
        # Arrange
        email = "alice@mergington.edu"

        # Act
        client.post("/activities/Soccer Team/signup", params={"email": email})
        client.post("/activities/Basketball Team/signup", params={"email": email})
        response = client.get("/activities")

        # Assert
        data = response.json()
        assert email in data["Soccer Team"]["participants"]
        assert email in data["Basketball Team"]["participants"]

    def test_signup_respects_participant_data_integrity(self, client):
        """Test that signup doesn't corrupt activity metadata"""
        # Arrange
        activity_name = "Soccer Team"
        email = "alice@mergington.edu"

        # Act
        client.post(f"/activities/{activity_name}/signup", params={"email": email})
        response = client.get("/activities")

        # Assert
        activity_data = response.json()[activity_name]
        assert activity_data["description"] == "Practice soccer skills and compete in matches"
        assert activity_data["schedule"] == "Tuesdays and Thursdays, 4:00 PM - 5:30 PM"
        assert activity_data["max_participants"] == 22


class TestUnregisterFromActivity:
    """Tests for DELETE /activities/{activity_name}/unregister endpoint"""

    def test_unregister_from_activity_success(self, client):
        """Test successful unregistration from an activity"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"  # Already signed up

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 200
        assert response.json()["message"] == f"Unregistered {email} from {activity_name}"

    def test_unregister_removes_participant_from_activity(self, client):
        """Test that unregister actually removes the participant"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # Act
        client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )
        response = client.get("/activities")

        # Assert
        participants = response.json()[activity_name]["participants"]
        assert email not in participants
        assert len(participants) == 1

    def test_unregister_from_nonexistent_activity_returns_404(self, client):
        """Test that unregistering from a non-existent activity returns 404"""
        # Arrange
        activity_name = "Nonexistent Club"
        email = "alice@mergington.edu"

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 404
        assert response.json()["detail"] == "Activity not found"

    def test_unregister_nonregistered_student_returns_400(self, client):
        """Test that unregistering a non-registered student returns 400"""
        # Arrange
        activity_name = "Soccer Team"
        email = "alice@mergington.edu"  # Not signed up

        # Act
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 400
        assert response.json()["detail"] == "Student is not registered for this activity"

    def test_unregister_does_not_allow_duplicate_unregisters(self, client):
        """Test that attempting to unregister twice prevents the second attempt"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # Act
        client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )
        response = client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )

        # Assert
        assert response.status_code == 400
        assert response.json()["detail"] == "Student is not registered for this activity"

    def test_unregister_other_participants_remain(self, client):
        """Test that unregistering one participant doesn't affect others"""
        # Arrange
        activity_name = "Chess Club"
        email_to_remove = "michael@mergington.edu"
        email_to_keep = "daniel@mergington.edu"

        # Act
        client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email_to_remove}
        )
        response = client.get("/activities")

        # Assert
        participants = response.json()[activity_name]["participants"]
        assert email_to_remove not in participants
        assert email_to_keep in participants

    def test_signup_then_unregister_cycle(self, client):
        """Test the full signup-unregister cycle"""
        # Arrange
        activity_name = "Soccer Team"
        email = "alice@mergington.edu"

        # Act
        client.post(f"/activities/{activity_name}/signup", params={"email": email})
        response_after_signup = client.get("/activities")
        
        client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )
        response_after_unregister = client.get("/activities")

        # Assert
        assert email in response_after_signup.json()[activity_name]["participants"]
        assert email not in response_after_unregister.json()[activity_name]["participants"]

    def test_unregister_respects_activity_data_integrity(self, client):
        """Test that unregister doesn't corrupt activity metadata"""
        # Arrange
        activity_name = "Chess Club"
        email = "michael@mergington.edu"

        # Act
        client.delete(
            f"/activities/{activity_name}/unregister",
            params={"email": email}
        )
        response = client.get("/activities")

        # Assert
        activity_data = response.json()[activity_name]
        assert activity_data["description"] == "Learn strategies and compete in chess tournaments"
        assert activity_data["schedule"] == "Fridays, 3:30 PM - 5:00 PM"
        assert activity_data["max_participants"] == 12


class TestRootRedirect:
    """Tests for GET / endpoint"""

    def test_root_redirects_to_static_index(self, client):
        """Test that root path redirects to static/index.html"""
        # Arrange
        # (no additional setup needed)

        # Act
        response = client.get("/", follow_redirects=False)

        # Assert
        assert response.status_code == 307
        assert response.headers["location"] == "/static/index.html"
