# Verdict
I wouldn't ship/release the product because of all the below gaps and bugs found and having low confidence in test 
quality. But with my updates in API and UI tests I explained in the recording, I will ship because of more test coverage and accuracy now I have 
confidence to ship it. 

## App Defects/Gaps
### Original Tests
- They are order dependent, so can’t pickl one and run them. 
- `update()` method in `app/store.py` It checks that the booking_id exists and then overwrites the whole record. ALl create() guards should be added to update() path too, like end after start, at least one attendee, capacity, double booking, and even room existence — a `PUT` can move a booking into a room id that does not exist. This directly violates rule 5, and it is the largest single gap in the app.
- `_overlap()` method in the same above-mentioned file fails back-to-back booking. Remove the `=` op and tests pass.
- I didn’t see `Update` button in the UI to update an existing booking. But via API I can call an update method to update existing booking.

## Original API Tests
- **test_rooms_endpoint_responds**: `response` won’t fail at all as the assertion is checked `response is not None`. 
- **test_no_double_booking**: I am not sure if double booking is actually doing what It's supposed to do. The test doesn’t attempt a conflict booking to exercise double booking. 
    - _Bug_: Back-to-back bookings are rejected - The expression in `_overlap()` method is `start <= existing.end and end >= existing.start`. The comparisons should be strict(`start < existing.end and end > existing.start`); true overlaps and identical ranges are handled correctly either way, so only the boundary cases are wrong.
- **test_capacity_is_enforced**: Test never contacts the app and no API calls. It’s not testing the service, rather it’s testing Python’s comparison operator.
- **test_booking_fields_are_present**: This test depends on _test_create_booking_succeeds_. It's not a true comparison and other return keys like Start, End, and Attendees are not compared.
- **test_update_booking_returns_ok**: Again, this test depends on **test_create_booking_succeeds**. Gets replace by test_update_applies_the_change, test_update_enforces_the_same_rules_as_create
- **test_update_enforces_the_same_rules_as_create**: ‘end before start’ fails and the inputs to that test are fed in intentionally. Validation free in `update()` path - It just checks the ID and overwrites the record.
- **test_cancel_booking**: Always has to be last as it destroys the booking otherwise other tests can’t use that booking ID again.

## UI Cypress
- UI Update path is missed. Browser never issues s PUT to update existing booking. Rule 5 violated.
- All test specs are order dependent exactly the way API tests are.
- `fillbooking()` def never touches `#room` so all bookings lands on room 1 always.
### Specs
- **Load the page**: body can exist on any page, would also pass a 500 error page.
- **Creates a booking**: hard wait time for 2s, `#bookings` selector always exist but its list is not verified.
- **Show an error for an invalid booking**: selector `.validation-warning` doesn’t exist in the app
- **Prevent double booking**: spec isn’t trying to double book here.
- **Respect room capacity**: 3 attendees for Ellsworth room... The capacity is 4 and its missing assertions
- **Cancel booking**: `#booking li` length > 0 always passes and even if delete did nothing.

