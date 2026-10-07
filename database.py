import pandas as pd
from faker import Faker
import random
import hashlib

fake = Faker()

def generate_credentials(num_records=500):
    data = []
    departments = ['Engineering', 'HR', 'Finance', 'Executive', 'IT_Support']
    
    for _ in range(num_records):
        first = fake.first_name()
        last = fake.last_name()
        username = f"{first.lower()}.{last.lower()}"
        
        # Generate a realistic raw password, then hash it
        raw_password = fake.password(length=12)
        hashed_pw = hashlib.sha256(raw_password.encode()).hexdigest()
        
        data.append({
            "emp_id": fake.unique.random_number(digits=6),
            "username": username,
            "email": f"{username}@miragecorp.internal",
            "department": random.choice(departments),
            "password_hash": hashed_pw,
            "last_login_ip": fake.ipv4(),
            "last_login_time": fake.date_time_this_year().isoformat()
        })
        
    return pd.DataFrame(data)

if __name__ == "__main__":
    df = generate_credentials(500)
    df.to_csv("employee_credentials.csv", index=False)
    print(f"Successfully generated {len(df)} fake corporate credentials!")