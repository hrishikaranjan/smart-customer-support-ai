# Manual Testing Checklist

This document covers the manual testing required to verify the frontend and its integration with the backend.

**Before testing:**
- Start the backend and frontend applications.
- Keep the browser developer console open to check for errors.
- Check backend terminal logs if any operation fails.
- Mark each checkbox after completing the test.

**Backend automated tests:**

```bash
cd backend
python -m pytest -q
```

---

## 1. Customer Portal

### Navigation
- [ ] Verify that all sidebar links work: Support Chat, Track Order, My Tickets, and Conversations.
- [ ] Confirm that the backend connection status indicator is green.

### Support Chat
- [ ] Send "What is your refund policy?" and verify the typing indicator, response, and Sources chip.
- [ ] Ask "Where is ORD1001?" and verify that the correct order details are displayed.
- [ ] Ask "When will it arrive?" and confirm that the chatbot understands the previous order-related context.
- [ ] Ask "Where is ORD9999?" and verify that the chatbot reports that the order could not be found without inventing information.
- [ ] Ask an unrelated question, such as "Do you sell cars?" and verify that the chatbot responds appropriately and offers to create a support ticket.
- [ ] Send an angry or frustrated message and verify that a support ticket is created.
- [ ] Send another angry message and confirm that a duplicate ticket is not created.
- [ ] Refresh the page and verify that the conversation is restored.
- [ ] Select **Clear Chat** and confirm that a new conversation starts while the previous conversation remains accessible under Conversations.
- [ ] Stop the backend and send a message. Verify that a friendly error message with a **Try Again** option appears.
- [ ] Restart the backend and select **Try Again**. Confirm that the message is sent successfully.

### Track Order
- [ ] Test order IDs ORD1001, ORD1003, and ORD1004.
- [ ] Verify that the correct order information is displayed for each valid order.
- [ ] Confirm that refund-related orders display the appropriate refund information.
- [ ] Test ORD9999 and an invalid input such as "abc". Verify that appropriate error messages appear.

### My Tickets
- [ ] Submit the ticket form without entering any information and verify field-level validation.
- [ ] Submit a valid support ticket and confirm that a ticket ID is generated.
- [ ] Track the ticket using the correct ticket ID and email address.
- [ ] Enter an incorrect email address and verify that the ticket cannot be accessed.

### Conversations
- [ ] Verify that previous conversations appear in the conversation list.
- [ ] Test conversation search.
- [ ] Open an existing conversation and verify that its messages load correctly.
- [ ] Select **Continue Conversation** and confirm that the chat opens with its previous message history.

---

## 2. Staff Portal – Agent

### Authentication
- [ ] Navigate to `/dashboard` while logged out and verify that the application redirects to the login page.
- [ ] Enter an incorrect password and verify that an appropriate error appears.
- [ ] Log in using valid agent credentials.

### Dashboard
- [ ] Verify that dashboard statistics match the ticket queue.
- [ ] Create a new ticket and select **Refresh**.
- [ ] Confirm that the dashboard totals update correctly.

### Ticket Management
- [ ] Test ticket search.
- [ ] Apply status and priority filters.
- [ ] Clear all filters and verify that the complete ticket list returns.
- [ ] Verify that the empty-state message appears when no tickets match the selected filters.
- [ ] Open the new ticket dialog and test its validation.
- [ ] Create a new ticket successfully.
- [ ] Open a ticket and update its status and priority.
- [ ] Reload the page and confirm that the changes have been saved.

### Notes and Export
- [ ] Add an internal note to a ticket.
- [ ] Add a customer-visible note.
- [ ] Open the customer's ticket-tracking page and verify that only the customer-visible note is displayed.
- [ ] Select **Export CSV** and verify that the file downloads successfully.
- [ ] Log out and confirm that the session ends.
- [ ] Attempt to access `/knowledge-base` as an agent and verify that access is denied.

---

## 3. Admin Portal

### Knowledge Base Management
- [ ] Log in using valid admin credentials.
- [ ] Add a new FAQ and verify that the application confirms the knowledge index has been rebuilt.
- [ ] Ask the chatbot a question related to the new FAQ and verify that it uses the updated information.
- [ ] Edit the FAQ answer and ask the chatbot the same question again.
- [ ] Confirm that the updated answer is returned.
- [ ] Delete the FAQ and verify that the chatbot no longer retrieves the deleted information.
- [ ] Select **Rebuild Index** and confirm that the operation completes successfully.
- [ ] Verify that policy documents can be viewed.

---

## 4. Responsive Design

Test the application at approximately **390 px screen width**.

- [ ] Verify that the sidebar opens and closes using the menu button.
- [ ] Confirm that tables can scroll horizontally without breaking the layout.
- [ ] Verify that forms stack vertically and remain usable.
- [ ] Check that buttons, text, cards, and navigation elements fit properly on the screen.

---

## Testing Completion

After completing the checklist:

- Review browser console errors.
- Review backend logs for failed requests.
- Confirm that customer, agent, and admin workflows operate correctly.
- Record any failed test cases and the steps required to reproduce them.

**Note:** This checklist covers manual verification. Automated backend tests should also pass before considering the application ready for deployment.