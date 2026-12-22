# contacts

- Contacts: const result = await Pocket.contacts.pick({multiple:false}) returns {contacts:[{name,phones:[{label,value}],emails:[{label,value}]}]}. Each call opens the system picker and returns only selected contacts, never the entire address book. multiple:true permits 1–10 people; up to 20 phone numbers/emails per person. Do not call on page entry or automatically save/upload/send contacts to AI. Preserve the page on cancellation.
