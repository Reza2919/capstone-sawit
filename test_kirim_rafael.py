import unittest
from kirim_rafael import validate_registration_response, canonical_ripeness


def response(local_id, bio_uid, status="EXISTING_REUSED"):
    return {"status": "OK", "results": [{
        "local_id": local_id, "bio_uid": bio_uid, "status": status,
        "action": "REGISTER_PASSPORT",
        "haqi_payload": {"local_id": local_id, "bio_uid": bio_uid},
    }]}


class RegistrationResponseTests(unittest.TestCase):
    def test_transport_uses_only_three_requested_ripeness_names(self):
        self.assertEqual([canonical_ripeness(x) for x in ["MATANG", "MENTAH", "OVERRIPE"]],
                         ["matang", "belum matang", "terlalu matang"])
        self.assertEqual([canonical_ripeness(x) for x in ["ripe", "unripe", "overripe"]],
                         ["matang", "belum matang", "terlalu matang"])

    def test_missing_maturity_is_not_fabricated_into_a_class(self):
        for value in [None, "", "UNKNOWN"]:
            with self.assertRaises(ValueError):
                canonical_ripeness(value)

    def test_new_maintenance_response_is_accepted_with_matching_requested_id(self):
        data = response("TBS_001", "uid-new", "MAINTENANCE_UPDATED")
        data["results"][0].update(action="UPDATE_MAINTENANCE", requested_id="TBS_001")
        self.assertEqual(validate_registration_response(data, "TBS_001", {}), "uid-new")

    def test_maintenance_cannot_update_a_different_requested_id(self):
        data = response("TBS_001", "uid-new", "MAINTENANCE_UPDATED")
        data["results"][0].update(action="UPDATE_MAINTENANCE", requested_id="TBS_002")
        with self.assertRaises(ValueError):
            validate_registration_response(data, "TBS_001", {})

    def test_existing_same_identity_can_be_reused(self):
        seen = {}
        validate_registration_response(response("TBS_001", "uid-1"), "TBS_001", seen)
        validate_registration_response(response("TBS_001", "uid-1"), "TBS_001", seen)

    def test_actual_collision_shape_is_rejected_despite_ok_status(self):
        seen = {}
        validate_registration_response(response("TBS_001", "uid-1"), "TBS_001", seen)
        with self.assertRaisesRegex(ValueError, "collision"):
            validate_registration_response(response("TBS_003", "uid-1"), "TBS_003", seen)

    def test_wrong_identity_in_dashboard_payload_is_rejected(self):
        data = response("TBS_003", "uid-3")
        data["results"][0]["haqi_payload"]["local_id"] = "TBS_001"
        with self.assertRaises(ValueError):
            validate_registration_response(data, "TBS_003", {})

    def test_distinct_identities_and_created_status_are_accepted(self):
        seen = {}
        validate_registration_response(response("TBS_001", "uid-1"), "TBS_001", seen)
        validate_registration_response(response("TBS_003", "uid-3", "PASSPORT_CREATED"), "TBS_003", seen)
        self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
