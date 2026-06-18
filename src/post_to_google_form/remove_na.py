#! env/bin/python
import json

with open("data.json", "r") as f:
    data = json.load(f)

# filtered_data = [entry for entry in data if entry.get(
#     "address") and entry["address"].strip().lower() not in ["n/a", "na"]]

filtered_data = [entry for entry in data if entry.get(
    "name") in ['Osinschi Iyke', 'David Akinola', 'Tolulope Aworinde', 'Uzonna Nwangwa']]

with open("to_resend.json", "w") as f:
    json.dump(filtered_data, f, indent=2)
