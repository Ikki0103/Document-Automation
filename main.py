import os 

from dotenv import load_dotenv
from datetime import datetime
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# Document id of working document
load_dotenv()
DOCUMENT_ID = os.getenv("DOCUMENT_ID")

if not DOCUMENT_ID:
    raise ValueError("DOCUMENT_ID is not set in the environment variables.")

SCOPES = ['https://www.googleapis.com/auth/drive']

def login():
    """
    Handles Google authentication and returns credentials.
    """

    creds = None

    # Check if token.json exists
    if os.path.exists("token.json"):

        creds = Credentials.from_authorized_user_file(
            "token.json", SCOPES
        )

    # Check if credentials are valid
    if creds and creds.valid:
        print("Using existing Google credentials.")
        return creds

    # Refresh expired credentials
    if creds and creds.expired and creds.refresh_token:

        print("Refreshing Google credentials...")

        creds.refresh(Request())

    else:
        # Perform Google OAuth login
        print("Opening Google login...")

        flow = InstalledAppFlow.from_client_secrets_file(
            "credentials.json",
            SCOPES
        )

        creds = flow.run_local_server(port=0)

    # Save credentials
    with open("token.json", "w") as token:
        token.write(creds.to_json())

    print("Google authentication successful!")

    return creds        
    
def patient_information():
    print("=====Patient Information===\n")
    name= ''
    charges= ''
    pages= ''
    while not name:
        name = input("Enter the patient's name: ")
        if not name:
            print("Patient's name cannot be empty. Please try again.")
    while True:
        birth_date=input("Enter the patient's birth date (MM/DD/YYYY): ").strip()
        try:
            datetime.strptime(birth_date, "%m/%d/%Y")
            break
        except ValueError:
            print("Invalid date format. Please enter the date in MM/DD/YYYY format.")
    while not pages:
        pages = input("Enter the number of pages: ")
        if not pages:
            print("Number of pages cannot be empty. Please try again.")
    while not charges:
        charges = float(input("Enter the patient's charges: "))
        if not charges:
            print("Charges cannot be empty. Please try again.")
    return name, birth_date,pages, charges

def copying_documents(drive, template_id, new_name):

    new_file = drive.files().copy(
        fileId=template_id,
        body={"name": new_name}
    ).execute()

    new_document_id = new_file["id"]

    print(f"Document copied successfully. New document ID: {new_document_id}")

    return new_document_id

def replace_placeholders(docs, document_id, values):
    """
    Replaces placeholders in the copied Google Docs document.

    Works with placeholders in:
    - Regular paragraphs
    - Table cells
    - Other supported document text locations
    """

    requests = []

    # Loop through the placeholder dictionary
    for placeholder, value in values.items():

        requests.append({
            "replaceAllText": {
                "containsText": {
                    "text": placeholder,
                    "matchCase": True
                },
                "replaceText": str(value)
            }
        })

    # Send all replacement requests to Google Docs
    result = docs.documents().batchUpdate(
        documentId=document_id,
        body={
            "requests": requests
        }
    ).execute()

    # Display replacement results
    for placeholder, reply in zip(
        values, result["replies"]
    ):

        count = reply.get(
            "replaceAllText", {}
        ).get("occurrencesChanged", 0)

        print(
            f"Replaced '{placeholder}' {count} time(s)."
        )

    print("\nAll placeholders have been replaced successfully.")

def main():
    print(f"Logging in to Google Drive...")
    creds = login()
    drive = build('drive', 'v3', credentials=creds)
    docs = build('docs', 'v1', credentials=creds)
    name, birth_date,pages, charges = patient_information()
    print(f"\nCreating document...")
    new_document_id=copying_documents(drive,DOCUMENT_ID,name)
    
    values={
        "[billing date]":datetime.now().strftime("%B %d, %Y"),
        "[Today date]":datetime.now().strftime("%B %d, %Y"),
        "[Patient name]":name,
        "[pages]":pages,
        "[Date of Birth]":birth_date,
        "[$charge]": f"${charges:.2f}"
    }
    print(f"\nReplacing placeholders in the document...")
    replace_placeholders(docs,new_document_id,values)
    
    document_url=f"https://docs.google.com/document/d/{new_document_id}/edit"
    
    print("\n====================================")
    print("DOCUMENT CREATED SUCCESSFULLY!")
    print("====================================")

    print(f"Patient Name: {name}")
    print(f"Birth Date: {birth_date}")
    print(f"Charges: {charges:,.2f}")

    print("\nGenerated Google Docs:")
    print(document_url)
if __name__ == "__main__":
    main()
