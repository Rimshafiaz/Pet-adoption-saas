import secrets
import uuid
from datetime import date, datetime, time
from decimal import Decimal
from pathlib import Path

import httpx
from sqlalchemy import func, select, text
from sqlalchemy.dialects.postgresql import insert

from app.infrastructure.config import get_settings
from app.infrastructure.persistence.database import SessionLocal
from app.infrastructure.persistence.tables import (
    adoption_applications,
    health_checkups,
    pets,
    shelters,
    users,
    vaccinations,
)

BACKEND = Path(__file__).resolve().parents[1]
ACCOUNTS_FILE = BACKEND / ".env.test-accounts"
FRONTEND_ENV = BACKEND.parent / "frontend" / ".env.local"
NAMESPACE = uuid.UUID("6f1d2b1e-6c4a-4f1e-9a8e-2f6f3c1d7b20")

SHELTERS = {
    "madad": {
        "email": "madad.rescue@petadoption.dev",
        "display_name": "Madad Animal Rescue",
        "city": "Lahore",
        "phone": "0300-0000141",
        "description": "Small volunteer-run rescue near Bhatta Chowk. Most of our "
        "animals come in after road accidents or from people who can't keep them.",
    },
    "saya": {
        "email": "saya.shelter@petadoption.dev",
        "display_name": "Saya Animal Shelter",
        "city": "Lahore",
        "phone": "0321-0000287",
        "description": "Foster-based shelter. Animals live with volunteers in Johar "
        "Town and Model Town until they find a home, so we know their habits well.",
    },
    "gujranwala": {
        "email": "streetpaws.grw@petadoption.dev",
        "display_name": "Street Paws Gujranwala",
        "city": "Gujranwala",
        "phone": None,
        "description": "We feed and treat strays around Satellite Town. A few of "
        "them are ready for homes.",
    },
}

ADOPTERS = {
    "ayesha": {
        "email": "ayesha.adopter@petadoption.dev",
        "display_name": "Ayesha Siddiqui",
    },
    "bilal": {"email": "bilal.adopter@petadoption.dev", "display_name": "Bilal Ahmed"},
}

PETS = [
    {
        "key": "mishi",
        "shelter": "madad",
        "added": "2026-09-03",
        "name": "Mishi",
        "species": "cat",
        "breed": None,
        "sex": "female",
        "age_months": 24,
        "size": "small",
        "spay_neuter_status": "yes",
        "temperament": "Shy at first. Likes sitting on windowsills.",
        "description": "Found in a car park in Gulberg with a cut on her ear. "
        "It healed fine. Uses the litter box.",
        "vaccinations": [
            ("Tricat (FVRCP)", "2026-09-10", "2027-09-10", "Dr. Sana Tariq"),
            ("Rabies", "2026-09-10", "2027-09-10", "Dr. Sana Tariq"),
        ],
        "checkups": [
            (
                "2026-09-04",
                "Dr. Sana Tariq",
                "3.10",
                "Ear wound cleaned, stitches not needed.",
                "2026-09-18",
            ),
            (
                "2026-09-18",
                "Dr. Sana Tariq",
                "3.25",
                "Wound healed. Spayed same day.",
                "2027-03-18",
            ),
        ],
    },
    {
        "key": "simba",
        "shelter": "madad",
        "added": "2026-09-15",
        "name": "Simba",
        "species": "cat",
        "breed": "Persian mix",
        "sex": "male",
        "age_months": 36,
        "size": "medium",
        "spay_neuter_status": "yes",
        "temperament": "Lazy, very food motivated",
        "medical_conditions": "Tear staining, eyes need wiping daily.",
        "description": "His owners moved abroad and left him with us. Needs brushing "
        "a couple of times a week or the fur mats.",
        "vaccinations": [
            ("Tricat (FVRCP)", "2026-03-02", "2027-03-02", "Pet Care Clinic, Gulberg")
        ],
        "checkups": [
            (
                "2026-09-16",
                "Dr. Imran Bhatti",
                "4.80",
                "Slightly overweight. Teeth ok.",
                "2027-03-16",
            )
        ],
    },
    {
        "key": "moti",
        "shelter": "madad",
        "added": "2026-10-01",
        "name": "Moti",
        "species": "dog",
        "breed": "Desi",
        "sex": "male",
        "age_months": None,
        "size": "large",
        "spay_neuter_status": "unknown",
        "temperament": "Calm with people, barks at other dogs",
        "medical_conditions": "Old fracture on back left leg, walks with a slight limp.",
        "description": "Street dog from Bhatta Chowk. Vet thinks he's somewhere "
        "between 4 and 6. Walks well on a leash.",
        "vaccinations": [("Rabies", "2026-10-02", "2027-10-02", "Dr. Imran Bhatti")],
        "checkups": [
            (
                "2026-10-02",
                "Dr. Imran Bhatti",
                "24.50",
                "X-ray shows an old healed fracture. No pain on handling.",
                None,
            )
        ],
    },
    {
        "key": "coco",
        "shelter": "madad",
        "added": "2026-10-04",
        "name": "Coco",
        "species": "dog",
        "breed": "Desi mix",
        "sex": "female",
        "age_months": 4,
        "size": "small",
        "spay_neuter_status": "no",
        "temperament": "Playful, chews everything",
        "description": "One of three puppies found under a fruit stall. Coco was the "
        "brave one.",
        "vaccinations": [
            ("DHPPi", "2026-10-05", "2026-11-02", "Dr. Sana Tariq"),
            ("DHPPi", "2026-11-02", "2026-11-30", "Dr. Sana Tariq"),
        ],
        "checkups": [
            (
                "2026-10-05",
                "Dr. Sana Tariq",
                "2.40",
                "Dewormed. A bit underweight.",
                "2026-11-02",
            ),
            (
                "2026-11-02",
                "Dr. Sana Tariq",
                "4.10",
                "Gaining weight well.",
                "2026-12-14",
            ),
        ],
    },
    {
        "key": "bholu",
        "shelter": "madad",
        "added": "2026-08-20",
        "status": "reserved",
        "name": "Bholu",
        "species": "dog",
        "breed": None,
        "sex": "male",
        "age_months": 7,
        "size": "medium",
        "spay_neuter_status": "no",
        "temperament": "Gentle, a bit clumsy",
        "description": "Came in with mange in August. Coat has mostly grown back.",
        "vaccinations": [
            ("DHPPi", "2026-09-01", "2026-09-29", "Dr. Imran Bhatti"),
            ("DHPPi", "2026-09-29", "2027-09-29", "Dr. Imran Bhatti"),
            ("Rabies", "2026-09-29", "2027-09-29", "Dr. Imran Bhatti"),
        ],
        "checkups": [
            (
                "2026-08-21",
                "Dr. Imran Bhatti",
                "8.20",
                "Sarcoptic mange. Started treatment.",
                "2026-09-04",
            ),
            ("2026-09-04", "Dr. Imran Bhatti", "9.00", "Skin improving.", "2026-10-02"),
            ("2026-10-30", "Dr. Imran Bhatti", "11.60", "Mange cleared.", None),
        ],
    },
    {
        "key": "kali",
        "shelter": "madad",
        "added": "2026-09-08",
        "status": "archived",
        "name": "Kali",
        "species": "cat",
        "breed": None,
        "sex": "female",
        "age_months": None,
        "size": "small",
        "spay_neuter_status": "yes",
        "temperament": "Feral",
        "description": "Didn't settle indoors at all. Spayed and released back to "
        "her colony.",
        "checkups": [
            ("2026-09-09", "Dr. Sana Tariq", "2.70", "TNR. Ear tipped.", None)
        ],
    },
    {
        "key": "pista",
        "shelter": "madad",
        "added": "2026-11-12",
        "name": "Pista",
        "species": "bird",
        "breed": "Ringneck parrot",
        "sex": "male",
        "age_months": None,
        "size": "small",
        "spay_neuter_status": "unknown",
        "temperament": "Talks a little, bites if startled",
        "medical_conditions": "Wings were clipped, feathers growing back.",
        "description": "A family in Shadman gave him to us. Says 'Mitthu' and "
        "whistles a lot in the morning.",
        "checkups": [("2026-11-13", "Dr. Hira Malik", "0.12", None, None)],
    },
    {
        "key": "gola",
        "shelter": "madad",
        "added": "2026-10-22",
        "name": "Gola",
        "species": "rabbit",
        "breed": "Lionhead mix",
        "sex": "female",
        "age_months": 10,
        "size": "small",
        "spay_neuter_status": "yes",
        "description": "Mostly litter trained. Needs to be let out of the cage to "
        "run every day.",
        "vaccinations": [("RHDV2", "2026-10-25", "2027-10-25", "Dr. Hira Malik")],
        "checkups": [
            ("2026-10-25", "Dr. Hira Malik", "1.80", "Teeth fine.", "2027-04-25")
        ],
    },
    {
        "key": "sheru",
        "shelter": "madad",
        "added": "2026-09-01",
        "status": "adopted",
        "adopter": "test",
        "adopted_on": "2026-10-18",
        "name": "Sheru",
        "species": "dog",
        "breed": "German Shepherd mix",
        "sex": "male",
        "age_months": 60,
        "size": "large",
        "spay_neuter_status": "yes",
        "temperament": "Loyal, needs exercise",
        "description": "Used to guard a factory in Kot Lakhpat. Retired when it closed.",
        "vaccinations": [
            ("Rabies", "2026-09-02", "2027-09-02", "Dr. Imran Bhatti"),
            ("DHPPi + L", "2026-09-02", "2027-09-02", "Dr. Imran Bhatti"),
        ],
        "checkups": [
            (
                "2026-09-02",
                "Dr. Imran Bhatti",
                "34.00",
                "Healthy. Neutered.",
                "2027-09-02",
            )
        ],
    },
    {
        "key": "milo",
        "shelter": "saya",
        "added": "2026-09-25",
        "name": "Milo",
        "species": "cat",
        "breed": "Siamese mix",
        "sex": "male",
        "age_months": 14,
        "size": "medium",
        "spay_neuter_status": "yes",
        "temperament": "Talkative, follows you around",
        "description": "Very vocal. Gets along with the two other cats in his foster home.",
        "vaccinations": [
            (
                "Tricat (FVRCP)",
                "2026-06-11",
                "2027-06-11",
                "Paws & Claws Vet, Johar Town",
            ),
            ("Rabies", "2026-06-11", "2027-06-11", "Paws & Claws Vet, Johar Town"),
        ],
        "checkups": [("2026-09-26", "Dr. Ahsan Qureshi", "4.20", None, "2027-03-26")],
    },
    {
        "key": "billo",
        "shelter": "saya",
        "added": "2026-10-10",
        "name": "Billo",
        "species": "cat",
        "breed": None,
        "sex": "female",
        "age_months": 5,
        "size": "small",
        "spay_neuter_status": "no",
        "description": "Bottle fed by a volunteer from about three weeks old. Eating "
        "dry food now and doing well.",
        "vaccinations": [
            ("Tricat (FVRCP)", "2026-09-20", "2026-10-18", "Dr. Ahsan Qureshi"),
            ("Tricat (FVRCP)", "2026-10-18", "2027-10-18", "Dr. Ahsan Qureshi"),
        ],
        "checkups": [("2026-10-18", "Dr. Ahsan Qureshi", "1.60", None, "2027-01-18")],
    },
    {
        "key": "ginger",
        "shelter": "saya",
        "added": "2026-10-10",
        "name": "Ginger",
        "species": "cat",
        "breed": None,
        "sex": "male",
        "age_months": 5,
        "size": "small",
        "spay_neuter_status": "no",
        "temperament": "Loud",
        "description": "Billo's brother. Bigger than her and a lot noisier.",
        "vaccinations": [
            ("Tricat (FVRCP)", "2026-09-20", "2026-10-18", "Dr. Ahsan Qureshi")
        ],
        "checkups": [
            (
                "2026-09-20",
                "Dr. Ahsan Qureshi",
                "1.10",
                "Missed second vaccine, had a cold.",
                "2026-11-15",
            )
        ],
    },
    {
        "key": "lucy",
        "shelter": "saya",
        "added": "2026-10-28",
        "name": "Lucy",
        "species": "dog",
        "breed": "Labrador mix",
        "sex": "female",
        "age_months": 48,
        "size": "large",
        "spay_neuter_status": "yes",
        "temperament": "Friendly, pulls on the lead",
        "medical_conditions": "Early hip dysplasia. On joint supplements.",
        "description": "Her family moved into a flat and couldn't keep her. House "
        "trained and loves car rides.",
        "vaccinations": [
            ("DHPPi + L", "2026-02-14", "2027-02-14", None),
            ("Rabies", "2026-02-14", "2027-02-14", None),
        ],
        "checkups": [
            (
                "2026-10-29",
                "Dr. Ahsan Qureshi",
                "29.40",
                "Stiff after long walks. Keep weight down.",
                "2027-01-29",
            )
        ],
    },
    {
        "key": "tommy",
        "shelter": "saya",
        "added": "2026-08-30",
        "name": "Tommy",
        "species": "dog",
        "breed": "Desi",
        "sex": "male",
        "age_months": 18,
        "size": "medium",
        "spay_neuter_status": "yes",
        "description": "Hit by a rickshaw near Thokar Niaz Baig. Took two months "
        "but he's fully recovered.",
        "vaccinations": [
            ("Rabies", "2026-09-05", "2027-09-05", "Dr. Ahsan Qureshi"),
            ("DHPPi + L", "2026-09-05", "2027-09-05", "Dr. Ahsan Qureshi"),
        ],
        "checkups": [
            (
                "2026-08-31",
                "Dr. Ahsan Qureshi",
                "14.20",
                "Fractured front leg, splinted.",
                "2026-09-28",
            ),
            ("2026-09-28", "Dr. Ahsan Qureshi", "15.00", "Splint off.", "2026-10-26"),
            ("2026-10-26", "Dr. Ahsan Qureshi", "16.10", "Walking normally.", None),
        ],
    },
    {
        "key": "rani",
        "shelter": "saya",
        "added": "2026-09-12",
        "status": "reserved",
        "name": "Rani",
        "species": "dog",
        "breed": "Desi",
        "sex": "female",
        "age_months": 30,
        "size": "medium",
        "spay_neuter_status": "yes",
        "temperament": "Quiet. Takes a while to trust men.",
        "description": "Was living outside a school in Wapda Town. Very gentle with kids.",
        "vaccinations": [("Rabies", "2026-09-14", "2027-09-14", "Dr. Ahsan Qureshi")],
        "checkups": [("2026-09-14", "Dr. Ahsan Qureshi", "17.50", None, "2027-03-14")],
    },
    {
        "key": "snowy",
        "shelter": "saya",
        "added": "2026-11-20",
        "name": "Snowy",
        "species": "rabbit",
        "breed": None,
        "sex": "male",
        "age_months": None,
        "size": "small",
        "spay_neuter_status": "unknown",
        "description": "Found in a park in Model Town, probably someone's pet. "
        "Eats a lot of dhania.",
    },
    {
        "key": "chintu",
        "shelter": "saya",
        "added": "2026-08-18",
        "status": "adopted",
        "adopter": "ayesha",
        "adopted_on": "2026-09-30",
        "name": "Chintu",
        "species": "cat",
        "breed": "Persian",
        "sex": "male",
        "age_months": 96,
        "size": "medium",
        "spay_neuter_status": "yes",
        "temperament": "Calm, sleeps most of the day",
        "medical_conditions": "Early kidney disease. On a renal diet.",
        "description": "Senior cat. His owner passed away and the family brought him in.",
        "vaccinations": [("Tricat (FVRCP)", "2026-01-20", "2027-01-20", None)],
        "checkups": [
            (
                "2026-08-19",
                "Dr. Ahsan Qureshi",
                "3.90",
                "Bloods show raised kidney values.",
                "2026-11-19",
            ),
            (
                "2026-09-20",
                "Dr. Ahsan Qureshi",
                "3.95",
                "Stable on new food.",
                "2026-12-20",
            ),
        ],
    },
    {
        "key": "tiger",
        "shelter": "saya",
        "added": "2026-10-03",
        "status": "archived",
        "name": "Tiger",
        "species": "cat",
        "breed": None,
        "sex": "male",
        "age_months": None,
        "size": "medium",
        "spay_neuter_status": "unknown",
        "description": "Listing taken down, his original owner turned up looking for him.",
    },
    {
        "key": "laali",
        "shelter": "gujranwala",
        "added": "2026-09-19",
        "name": "Laali",
        "species": "dog",
        "breed": "Desi",
        "sex": "female",
        "age_months": 24,
        "size": "medium",
        "spay_neuter_status": "yes",
        "temperament": "Friendly with other dogs",
        "description": "From the colony we feed in Satellite Town. Spayed at our camp "
        "in March.",
        "vaccinations": [
            ("Rabies", "2026-03-08", "2027-03-08", "Spay camp, Satellite Town"),
            ("DHPPi", "2026-09-21", "2027-09-21", "Dr. Usman Cheema"),
        ],
        "checkups": [
            ("2026-03-08", "Dr. Usman Cheema", "16.00", "Spayed.", None),
            ("2026-09-21", "Dr. Usman Cheema", "17.20", None, "2027-03-21"),
        ],
    },
    {
        "key": "kaalu",
        "shelter": "gujranwala",
        "added": "2026-10-15",
        "name": "Kaalu",
        "species": "dog",
        "breed": None,
        "sex": "male",
        "age_months": None,
        "size": "large",
        "spay_neuter_status": "unknown",
        "temperament": "Protective. Better with someone who has had dogs before.",
        "medical_conditions": "Healed bite wounds on the neck.",
        "description": "Big and loud but settles down once he knows you.",
        "checkups": [
            (
                "2026-10-16",
                "Dr. Usman Cheema",
                "31.00",
                "Bite wounds cleaned, antibiotics for a week.",
                "2026-10-23",
            )
        ],
    },
    {
        "key": "nimmo",
        "shelter": "gujranwala",
        "added": "2026-11-03",
        "name": "Nimmo",
        "species": "cat",
        "breed": None,
        "sex": "female",
        "age_months": 12,
        "size": "small",
        "spay_neuter_status": "no",
        "description": "Very small for her age but eats well.",
        "vaccinations": [
            ("Tricat (FVRCP)", "2026-11-04", "2027-11-04", "Dr. Usman Cheema")
        ],
    },
    {
        "key": "tota",
        "shelter": "gujranwala",
        "added": "2026-11-25",
        "name": "Tota",
        "species": "bird",
        "breed": "Budgie",
        "sex": "unknown",
        "age_months": None,
        "size": "small",
        "spay_neuter_status": "unknown",
        "description": "One of a pair. The other one went to a neighbour.",
    },
    {
        "key": "bruno",
        "shelter": "gujranwala",
        "added": "2026-11-08",
        "name": "Bruno",
        "species": "dog",
        "breed": "Rottweiler mix",
        "sex": "male",
        "age_months": 36,
        "size": "large",
        "spay_neuter_status": "no",
        "temperament": "Strong, needs training",
        "description": "Was kept chained on a rooftop. Not used to stairs or other "
        "dogs yet.",
        "vaccinations": [("Rabies", "2026-11-09", "2027-11-09", "Dr. Usman Cheema")],
        "checkups": [
            (
                "2026-11-09",
                "Dr. Usman Cheema",
                "36.50",
                "Underweight for his frame. Neck sore from the chain.",
                "2026-12-09",
            )
        ],
    },
    {
        "key": "mano",
        "shelter": "gujranwala",
        "added": "2026-11-28",
        "name": "Mano",
        "species": "cat",
        "breed": None,
        "sex": "female",
        "age_months": 2,
        "size": "small",
        "spay_neuter_status": "no",
        "description": "Found alone near the canal. Still learning to eat on her own.",
        "checkups": [
            (
                "2026-11-28",
                "Dr. Usman Cheema",
                "0.60",
                "Dewormed. Too young for vaccines.",
                "2026-12-12",
            )
        ],
    },
]

APPLICATIONS = [
    {
        "key": "bholu-bilal",
        "pet": "bholu",
        "applicant": "bilal",
        "status": "approved",
        "sent": "2026-11-20",
        "decided": "2026-11-26",
        "housing_type": "house",
        "has_garden": True,
        "other_pets": None,
        "experience": "Had a dog growing up.",
        "message": "We have a small lawn and my parents are home most of the day.",
        "shelter_notes": "Home visit done, family seems fine.",
    },
    {
        "key": "bholu-test",
        "pet": "bholu",
        "applicant": "test",
        "status": "pending",
        "sent": "2026-11-24",
        "housing_type": "apartment",
        "has_garden": False,
        "message": "Is he ok with being alone for a few hours?",
    },
    {
        "key": "rani-ayesha",
        "pet": "rani",
        "applicant": "ayesha",
        "status": "approved",
        "sent": "2026-11-15",
        "decided": "2026-11-22",
        "housing_type": "house",
        "has_garden": True,
        "other_pets": "One cat (Chintu, adopted from Saya)",
        "experience": "First dog.",
        "message": "My kids met her at the adoption day and keep asking about her.",
    },
    {
        "key": "sheru-test",
        "pet": "sheru",
        "applicant": "test",
        "status": "approved",
        "sent": "2026-10-02",
        "decided": "2026-10-10",
        "housing_type": "house",
        "has_garden": True,
        "experience": "Two German Shepherds before.",
        "message": "We live near Johar Town, big yard.",
    },
    {
        "key": "sheru-bilal",
        "pet": "sheru",
        "applicant": "bilal",
        "status": "rejected",
        "sent": "2026-10-05",
        "decided": "2026-10-18",
        "housing_type": "apartment",
        "has_garden": False,
        "message": "I can take him on long walks every evening.",
    },
    {
        "key": "chintu-ayesha",
        "pet": "chintu",
        "applicant": "ayesha",
        "status": "approved",
        "sent": "2026-09-10",
        "decided": "2026-09-20",
        "housing_type": "house",
        "has_garden": None,
        "experience": "Have looked after my grandmother's cats.",
        "message": "Happy to manage his diet, our vet is close by.",
    },
    {
        "key": "lucy-test",
        "pet": "lucy",
        "applicant": "test",
        "status": "pending",
        "sent": "2026-11-29",
        "housing_type": "house",
        "has_garden": True,
        "message": "Does she get along with children?",
    },
    {
        "key": "milo-bilal",
        "pet": "milo",
        "applicant": "bilal",
        "status": "pending",
        "sent": "2026-11-27",
        "housing_type": "apartment",
        "has_garden": False,
        "other_pets": None,
        "message": "I work from home so he won't be alone much.",
    },
    {
        "key": "moti-ayesha",
        "pet": "moti",
        "applicant": "ayesha",
        "status": "pending",
        "sent": "2026-11-30",
        "housing_type": "house",
        "has_garden": True,
        "message": "Can his leg handle stairs?",
    },
    {
        "key": "tommy-bilal",
        "pet": "tommy",
        "applicant": "bilal",
        "status": "rejected",
        "sent": "2026-09-30",
        "decided": "2026-10-06",
        "housing_type": "apartment",
        "has_garden": False,
        "message": "Interested in Tommy.",
        "shelter_notes": "Building doesn't allow dogs, confirmed with applicant.",
    },
]


def seed_id(*parts: str) -> uuid.UUID:
    return uuid.uuid5(NAMESPACE, "/".join(parts))


def at(day: str, hour: int = 11) -> datetime:
    return datetime.combine(date.fromisoformat(day), time(hour)).astimezone()


def read_env(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    pairs = (
        line.split("=", 1) for line in path.read_text().splitlines() if "=" in line
    )
    return {key.strip(): value.strip() for key, value in pairs}


def credentials_for(key: str, email: str) -> tuple[str, str]:
    accounts = read_env(ACCOUNTS_FILE)
    password_key = f"SEED_{key.upper()}_PASSWORD"
    if password_key not in accounts:
        with ACCOUNTS_FILE.open("a") as handle:
            handle.write(f"SEED_{key.upper()}_EMAIL={email}\n")
            handle.write(f"{password_key}={secrets.token_urlsafe(24)}\n")
        ACCOUNTS_FILE.chmod(0o600)
        accounts = read_env(ACCOUNTS_FILE)
    return email, accounts[password_key]


def ensure_auth_account(client: httpx.Client, key: str, email: str) -> uuid.UUID:
    email, password = credentials_for(key, email)
    body = {"email": email, "password": password}
    response = client.post("/token", params={"grant_type": "password"}, json=body)
    if response.status_code != 200:
        response = client.post("/signup", json=body)
    response.raise_for_status()
    return uuid.UUID(response.json()["user"]["id"])


def insert_missing(db, table, rows: list[dict]) -> int:
    if not rows:
        return 0
    key = list(table.primary_key.columns)
    statement = (
        insert(table)
        .values(rows)
        .on_conflict_do_nothing(index_elements=[column.name for column in key])
        .returning(*key)
    )
    return len(db.execute(statement).all())


def main() -> None:
    settings = get_settings()
    anon_key = read_env(FRONTEND_ENV)["NEXT_PUBLIC_SUPABASE_ANON_KEY"]
    auth = httpx.Client(
        base_url=f"{settings.supabase_url}/auth/v1",
        headers={"apikey": anon_key},
        timeout=15,
    )

    user_ids = {}
    for key, profile in {**SHELTERS, **ADOPTERS}.items():
        user_ids[key] = ensure_auth_account(auth, key, profile["email"])

    with SessionLocal() as db:
        test_email = read_env(ACCOUNTS_FILE)["TEST_ADOPTER_EMAIL"]
        user_ids["test"] = db.scalar(
            select(users.c.id).where(users.c.email == test_email)
        )
        if user_ids["test"] is None:
            raise SystemExit(
                "Test adopter account is not onboarded; run the T3.6 setup first."
            )

        added = {
            "users": insert_missing(
                db,
                users,
                [
                    {
                        "id": user_ids[k],
                        "email": p["email"],
                        "display_name": p["display_name"],
                        "role": role,
                        "created_at": at("2026-08-15"),
                    }
                    for role, group in (("shelter", SHELTERS), ("adopter", ADOPTERS))
                    for k, p in group.items()
                ],
            ),
        }
        added["shelters"] = insert_missing(
            db,
            shelters,
            [
                {
                    "user_id": user_ids[k],
                    "city": p["city"],
                    "phone": p["phone"],
                    "description": p["description"],
                    "created_at": at("2026-08-15"),
                }
                for k, p in SHELTERS.items()
            ],
        )

        pet_rows, vaccination_rows, checkup_rows = [], [], []
        for pet in PETS:
            pet_id = seed_id("pet", pet["key"])
            adopted = pet.get("status") == "adopted"
            pet_rows.append(
                {
                    "id": pet_id,
                    "shelter_id": user_ids[pet["shelter"]],
                    "name": pet["name"],
                    "species": pet["species"],
                    "breed": pet["breed"],
                    "sex": pet["sex"],
                    "age_months": pet["age_months"],
                    "size": pet["size"],
                    "description": pet["description"],
                    "temperament": pet.get("temperament"),
                    "spay_neuter_status": pet["spay_neuter_status"],
                    "medical_conditions": pet.get("medical_conditions"),
                    "status": pet.get("status", "available"),
                    "adopter_id": user_ids[pet["adopter"]] if adopted else None,
                    "adopted_at": at(pet["adopted_on"], 16) if adopted else None,
                    "created_at": at(pet["added"]),
                    "updated_at": at(pet["added"]),
                }
            )
            for index, (name, given, due, by) in enumerate(pet.get("vaccinations", [])):
                vaccination_rows.append(
                    {
                        "id": seed_id("vaccination", pet["key"], str(index)),
                        "pet_id": pet_id,
                        "vaccine_name": name,
                        "administered_on": date.fromisoformat(given),
                        "next_due_on": date.fromisoformat(due) if due else None,
                        "administered_by": by,
                        "created_at": at(given, 14),
                    }
                )
            for index, (day, vet, weight, notes, nxt) in enumerate(
                pet.get("checkups", [])
            ):
                checkup_rows.append(
                    {
                        "id": seed_id("checkup", pet["key"], str(index)),
                        "pet_id": pet_id,
                        "checkup_date": date.fromisoformat(day),
                        "vet_name": vet,
                        "weight_kg": Decimal(weight) if weight else None,
                        "vet_notes": notes,
                        "next_checkup_date": date.fromisoformat(nxt) if nxt else None,
                        "created_at": at(day, 15),
                    }
                )

        added["pets"] = insert_missing(db, pets, pet_rows)
        added["vaccinations"] = insert_missing(db, vaccinations, vaccination_rows)
        added["health_checkups"] = insert_missing(db, health_checkups, checkup_rows)
        added["adoption_applications"] = insert_missing(
            db,
            adoption_applications,
            [
                {
                    "id": seed_id("application", a["key"]),
                    "pet_id": seed_id("pet", a["pet"]),
                    "applicant_id": user_ids[a["applicant"]],
                    "status": a["status"],
                    "housing_type": a["housing_type"],
                    "has_garden": a.get("has_garden"),
                    "other_pets": a.get("other_pets"),
                    "experience": a.get("experience"),
                    "message": a.get("message"),
                    "shelter_notes": a.get("shelter_notes"),
                    "decided_at": at(a["decided"], 17) if "decided" in a else None,
                    "created_at": at(a["sent"], 20),
                }
                for a in APPLICATIONS
            ],
        )
        db.commit()

        totals = {
            table: db.scalar(select(func.count()).select_from(text(table)))
            for table in added
        }
    for table, count in added.items():
        print(f"{table:22} added {count:>3}   total {totals[table]:>3}")


if __name__ == "__main__":
    main()
