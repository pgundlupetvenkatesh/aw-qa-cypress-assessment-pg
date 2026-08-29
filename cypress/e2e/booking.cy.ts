/// <reference types="cypress" />

const DAY = '2026-09-01';

function fillBooking(title: string, start: string, end: string, attendees = 2) {
  cy.get('#title').clear().type(title);
  cy.get('#start').clear().type(`${DAY}T${start}`);
  cy.get('#end').clear().type(`${DAY}T${end}`);
  cy.get('#attendees').clear().type(String(attendees));
  cy.get('#submit').click();
}

describe('Room booking', () => {
  beforeEach(() => {
    cy.request('POST', '/api/reset');
    cy.visit('/');
  });

  it('loads the page', () => {
    cy.get('h1').should('have.text', 'Room Booking');
    cy.get('#booking-form label').should('have.length', 5);
    cy.get('#room option').should('have.length', 3);
    cy.get('#submit').should('have.text', 'Book room');
    cy.get('#bookings li').should('exist');
  });

  it('creates a booking', () => {
    cy.intercept('POST', '/api/bookings').as('create');
    fillBooking('Sprint planning', '09:00', '10:00', 3);
    cy.wait('@create').its('response.statusCode').should('eq', 201);
    cy.get('#bookings li').should('have.length', 1);
    cy.get('#bookings [data-title]').should('have.text', 'Sprint planning');
    cy.get('#bookings [data-when]').should('contain', 'Ellsworth');
    cy.get('#error').should('have.text', '');
  });

  it('shows an error for an invalid booking', () => {
    cy.intercept('POST', '/api/bookings').as('create');
    fillBooking('Backwards', '11:00', '10:00');
    cy.wait('@create').its('response.statusCode').should('eq', 400);
    cy.get('#error').should('be.visible')
      .and('have.text', 'A booking must end after it starts');
    cy.get('#bookings li').should('not.contain', 'Backwards');
  });

  it('prevents double booking', () => {
    cy.intercept('POST', '/api/bookings').as('create');
    fillBooking('Retro A', '14:00', '15:00');
    cy.wait('@create').its('response.statusCode').should('eq', 201);

    fillBooking('Retro B', '14:30', '15:30');          // genuine overlaps
    cy.wait('@create').its('response.statusCode').should('eq', 409);
    cy.get('#error').should('have.text', 'Ellsworth is already booked for that time');
    cy.get('#bookings li').should('have.length', 1);
    cy.get('#bookings').should('not.contain', 'Retro B');
  });

  // This spec fails as _overlap method in store needs an update.
  it('allows back-to-back bookings', () => {
    cy.intercept('POST', '/api/bookings').as('create');
    fillBooking('Grooming', '09:00', '10:00', 2);
    cy.wait('@create').its('response.statusCode').should('eq', 201);

    fillBooking('Sprint review', '10:00', '11:00', 2);
    cy.wait('@create').its('response.statusCode').should('eq', 201);

    cy.get('#bookings li').should('have.length', 2);
  });

  it('respects room capacity', () => {
    cy.intercept('POST', '/api/bookings').as('create');
    fillBooking('Exactly full', '18:00', '19:00', 4);
    cy.wait('@create').its('response.statusCode').should('eq', 201);

    fillBooking('One too many', '19:30', '20:30', 5);
    cy.wait('@create').its('response.statusCode').should('eq', 400);

    cy.get('#error').should('have.text', 'Ellsworth holds 4 people, 5 requested');
    cy.get('#bookings li').should('have.length', 1);
    cy.get('#bookings').should('not.contain', 'One too many');
  });

  it('cancels a booking', () => {
    cy.intercept('DELETE', '/api/bookings/*').as('remove');
    fillBooking('Doomed', '09:00', '10:00', 2);
    cy.get('#bookings li').should('have.length', 1);

    cy.contains('#bookings li', 'Doomed').find('[data-delete]').click();
    cy.wait('@remove').its('response.statusCode').should('eq', 204);
    cy.get('#bookings [data-empty]').should('have.text', 'No bookings yet.');
    cy.get('#bookings [data-delete]').should('not.exist');
  });
});
