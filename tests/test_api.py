"""API tests for the room booking service."""

DAY = '2026-09-01'


def test_rooms_endpoint_responds(client):
    response = client.get('/api/rooms')
    assert response.status_code == 200


def test_rooms_are_returned(client):
    response = client.get('/api/rooms')
    assert response.status_code == 200

    rooms = response.json()
    assert isinstance(rooms, list)
    assert len(rooms) == 3
    assert {r['name'] for r in rooms} == {'Ellsworth', 'Fairmount', 'Rittenhouse'}
    assert next(r for r in rooms if r['name'] == 'Ellsworth')['capacity'] == 4


def test_create_booking_succeeds(client):
    payload = {
        'room_id': 1, 'title': 'Sprint planning',
        'start': f'{DAY}T09:00:00', 'end': f'{DAY}T10:00:00', 'attendees': 3,
    }
    response = client.post('/api/bookings', json=payload)
    assert response.status_code == 201

    booking = response.json()
    for i in ['id', 'room_id', 'attendees']:
        assert isinstance(booking[i], int) and booking[i] >= 1, f'Booking {i} is not an integer or greater than 1'
    assert {k: booking.get(k) for k in payload} == payload # Having.get() makes it more readable and avoid KeyError

    fetched = client.get(f"/api/bookings/{booking['id']}").json()
    assert fetched == booking

# Rule 4 tests
def test_back_to_back_bookings(client):
    book_1_payload = {'room_id': 3, 'title': 'Grooming', 'start': f'{DAY}T09:00:00', 'end': f'{DAY}T10:00:00', 'attendees': 3}
    book_1 = client.post('/api/bookings', json=book_1_payload)
    book_2_payload = {'room_id': 3, 'title': 'Sprint Review', 'start': f'{DAY}T10:00:00', 'end': f'{DAY}T11:00:00', 'attendees': 4}
    book_2 = client.post('/api/bookings', json=book_2_payload)

    for label, b in [('first booking', book_1), ('back-to-back booking', book_2)]:
        assert b.status_code == 201, f"{label} returned {b.status_code}, expected 201"

def test_no_double_booking(client):
    base_booking = {'room_id': 2, 'title': 'Planning', 'start': f'{DAY}T09:00:00', 'end': f'{DAY}T10:00:00', 'attendees': 3}
    base = client.post('/api/bookings', json=base_booking)
    identical_booking = {'room_id': 2, 'title': 'Identical', 'start': f'{DAY}T09:00:00', 'end': f'{DAY}T10:00:00', 'attendees': 3}
    identical = client.post('/api/bookings', json=identical_booking)
    partial_booking = {'room_id': 2, 'title': 'Partial', 'start': f'{DAY}T09:30:00', 'end': f'{DAY}T10:30:00', 'attendees': 3}
    partial = client.post('/api/bookings', json=partial_booking)
    contained_booking = {'room_id': 2, 'title': 'Contained', 'start': f'{DAY}T09:15:00', 'end': f'{DAY}T09:45:00', 'attendees': 3}
    contained = client.post('/api/bookings', json=contained_booking)

    assert base.status_code == 201
    for b in [identical, partial, contained]:
        assert b.status_code == 409, f"{b} booking assertion failed. Please check test_overlapping_booking_is_rejected"

def test_same_slot_in_different_room_is_allowed(client):
    room_1_payload = {'room_id': 1, 'title': 'Retro', 'start': f'{DAY}T16:00:00', 'end': f'{DAY}T17:00:00', 'attendees': 3}
    room_1 = client.post('/api/bookings', json=room_1_payload)
    room_2_payload = {'room_id': 2, 'title': 'Interview Pratik', 'start': f'{DAY}T16:00:00', 'end': f'{DAY}T17:00:00', 'attendees': 5}
    room_2 = client.post('/api/bookings', json=room_2_payload)


    for r in [room_1, room_2]:
        assert r.status_code == 201, f"{r} couldn't be booked"

# Testing Rule 3
def test_capacity_is_enforced(client):
    # Ellsworth
    at_cap = {'room_id': 1, 'title': 'Exactly full', 'start': f'{DAY}T20:00:00', 'end': f'{DAY}T21:00:00', 'attendees': 4}
    at = client.post('/api/bookings', json=at_cap)
    over_cap = {'room_id': 1, 'title': 'One too many', 'start': f'{DAY}T21:30:00', 'end': f'{DAY}T22:00:00', 'attendees': 5}
    over = client.post('/api/bookings', json=over_cap)

    assert at.status_code == 201, f"at capacity returned {at.status_code}, expected 201"
    assert over.status_code == 400, f"Over capacity returned {over.status_code}, expected 400"

# Testing rule 2
def test_booking_needs_at_least_one_attendee(client):
    min_cap = {'room_id': 1, 'title': 'Low Capacity', 'start': f'{DAY}T22:30:00', 'end': f'{DAY}T23:00:00',
               'attendees': 0}
    mini = client.post('/api/bookings', json=min_cap)

    assert mini.status_code == 400, f"Minimum capacity returned {mini.status_code}, expected 400"

def test_booking_fields_are_present(client):
    payload = {'room_id': 2, 'title': 'Field check', 'start': f'{DAY}T07:00:00', 'end': f'{DAY}T08:00:00', 'attendees': 3}
    create_booking = client.post('/api/bookings', json=payload)
    assert create_booking.status_code == 201, f"Booking creation failed: {create_booking.status_code}"

    created_booking = create_booking.json()
    get_booking = client.get(f"/api/bookings/{created_booking['id']}")
    assert get_booking.status_code == 200

    body = get_booking.json()
    assert set(body) == {'id', 'room_id', 'title', 'start', 'end', 'attendees'} # Check booking fields
    assert body['title'] == payload['title']
    assert body['room_id'] == payload['room_id']
    assert body['attendees'] == payload['attendees']

# Testing rule 5
def test_update_applies_the_change(client):
    original = {'room_id': 1, 'title': 'Standup', 'start': f'{DAY}T11:00:00', 'end': f'{DAY}T12:00:00', 'attendees': 2}
    created = client.post('/api/bookings', json=original)
    assert created.status_code == 201, f"setup booking failed: {created.status_code}"
    booking_id = created.json()['id']

    moved = {'room_id': 1, 'title': 'Standup (moved)', 'start': f'{DAY}T13:00:00', 'end': f'{DAY}T14:00:00', 'attendees': 4}
    updated = client.put(f'/api/bookings/{booking_id}', json=moved)
    assert updated.status_code == 200, f"update returned {updated.status_code}, expected 200"

    stored = client.get(f'/api/bookings/{booking_id}').json()
    assert {k: stored.get(k) for k in moved} == moved, f"update was not applied, stored: {stored}"


# A booking must not be treated as its own overlap on the update path.
def test_update_does_not_conflict_with_itself(client):
    original = {'room_id': 3, 'title': 'Retro', 'start': f'{DAY}T12:00:00', 'end': f'{DAY}T13:00:00', 'attendees': 6}
    created = client.post('/api/bookings', json=original)
    assert created.status_code == 201, f"setup booking failed: {created.status_code}"
    booking_id = created.json()['id']

    self_updates = [
        ('same slot, new title', {'room_id': 3, 'title': 'Retro (renamed)', 'start': f'{DAY}T12:00:00', 'end': f'{DAY}T13:00:00', 'attendees': 6}),
        ('shifted onto its own slot', {'room_id': 3, 'title': 'Retro (renamed)', 'start': f'{DAY}T12:30:00', 'end': f'{DAY}T13:30:00', 'attendees': 6}),
    ]

    for label, payload in self_updates:
        response = client.put(f'/api/bookings/{booking_id}', json=payload)
        assert response.status_code == 200, f"{label} returned {response.status_code}, expected 200"
        stored = client.get(f'/api/bookings/{booking_id}').json()
        assert {k: stored.get(k) for k in payload} == payload, f"{label} was not applied, stored: {stored}"


def test_update_enforces_the_same_rules_as_create(client):
    neighbour = {'room_id': 1, 'title': 'Neighbour', 'start': f'{DAY}T18:00:00', 'end': f'{DAY}T19:00:00', 'attendees': 2}
    assert client.post('/api/bookings', json=neighbour).status_code == 201, 'neighbour setup booking failed'

    target = {'room_id': 1, 'title': 'Target', 'start': f'{DAY}T14:30:00', 'end': f'{DAY}T15:30:00', 'attendees': 2}
    created = client.post('/api/bookings', json=target)
    assert created.status_code == 201, f"setup booking failed: {created.status_code}"
    booking_id = created.json()['id']

    invalid_updates = [
        ('end before start', 400, {'room_id': 1, 'title': 'Backwards', 'start': f'{DAY}T14:00:00', 'end': f'{DAY}T13:00:00', 'attendees': 2}),
        ('no attendees', 400, {'room_id': 1, 'title': 'Empty', 'start': f'{DAY}T14:30:00', 'end': f'{DAY}T15:30:00', 'attendees': 0}),
        ('over capacity', 400, {'room_id': 1, 'title': 'Too many', 'start': f'{DAY}T14:30:00', 'end': f'{DAY}T15:30:00', 'attendees': 5}),
        ('overlaps another booking', 409, {'room_id': 1, 'title': 'Clash', 'start': f'{DAY}T18:15:00', 'end': f'{DAY}T18:45:00', 'attendees': 2}),
        ('room does not exist', 404, {'room_id': 4242, 'title': 'Nowhere', 'start': f'{DAY}T14:30:00', 'end': f'{DAY}T15:30:00', 'attendees': 2}),
    ]

    for label, expected, payload in invalid_updates:
        response = client.put(f'/api/bookings/{booking_id}', json=payload)
        assert response.status_code == expected, f"{label} returned {response.status_code}, expected {expected}"

    stored = client.get(f'/api/bookings/{booking_id}').json()
    assert {k: stored.get(k) for k in target} == target, f"a rejected update still changed the booking: {stored}"

# Creates its own booking and deletes it
def test_cancel_booking(client):
    payload = {'room_id': 3, 'title': 'Cancel me', 'start': f'{DAY}T15:00:00', 'end': f'{DAY}T16:00:00', 'attendees': 2}
    created = client.post('/api/bookings', json=payload)
    assert created.status_code == 201, f"setup booking failed: {created.status_code}"
    booking_id = created.json()['id']

    deleted = client.delete(f'/api/bookings/{booking_id}')
    assert deleted.status_code == 204, f"delete returned {deleted.status_code}, expected 204"

    assert client.get(f'/api/bookings/{booking_id}').status_code == 404, 'booking is still readable after being cancelled'
    remaining = [b['id'] for b in client.get('/api/bookings').json()]
    assert booking_id not in remaining, f"booking {booking_id} is still listed: {remaining}"


# Deleting the same booking twice, and deleting an id that never existed.
def test_cancelling_a_missing_booking_is_rejected(client):
    payload = {'room_id': 3, 'title': 'Cancel me twice', 'start': f'{DAY}T16:30:00', 'end': f'{DAY}T17:30:00', 'attendees': 2}
    created = client.post('/api/bookings', json=payload)
    assert created.status_code == 201, f"setup booking failed: {created.status_code}"
    booking_id = created.json()['id']
    assert client.delete(f'/api/bookings/{booking_id}').status_code == 204, 'first delete failed'

    for label, target in [('already cancelled', booking_id), ('never existed', 9999)]:
        response = client.delete(f'/api/bookings/{target}')
        assert response.status_code == 404, f"deleting a booking that {label} returned {response.status_code}, expected 404"
