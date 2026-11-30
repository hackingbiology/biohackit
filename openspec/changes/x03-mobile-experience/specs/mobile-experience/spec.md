## ADDED Requirements

### Requirement: One read lists what is due, one call marks an intake
The API SHALL return, for one date and the signed-in user only, every due intake, therapy session and exercise session with its kind, name, time (or none), state (null until the user marks it) and the URL that marks it, and SHALL mark one intake through the existing owner-only state rule. Planned measurements SHALL be left out until M05 exists. No state SHALL be set by default.

#### Scenario: Due items are listed and marked in one tap
- **WHEN** the user has a due intake, therapy session and exercise session on a date and marks one intake as done
- **THEN** the list holds all three with state null, only that intake changes, another user's items are never listed and another user's intake id is a 404

### Requirement: Every page is usable on a phone
Every frontend route SHALL be usable at 320, 375 and 768 CSS px viewport width without horizontal scrolling, with every interactive target at least 24×24 CSS px, with text zoomable to 200 % without loss of content, and with no axe-core violation.

#### Scenario: No horizontal scroll at 320 px
- **WHEN** any route is rendered at a viewport 320 CSS px wide
- **THEN** the document scroll width is not greater than the viewport width

#### Scenario: Touch targets meet the minimum size
- **WHEN** any route is rendered at 375 CSS px
- **THEN** every link, button and form control has a target of at least 24×24 CSS px or the spacing exception of WCAG 2.2 2.5.8 applies

#### Scenario: Mobile gate blocks a page that fails
- **WHEN** a change adds or edits a route that fails one of the checks above
- **THEN** the mobile gate fails and names the route, the width and the check

### Requirement: The app can be installed and opened offline
The frontend SHALL be an installable PWA with valid icons and a service worker that caches the app shell, and SHALL show an offline page instead of a browser error when there is no connection.

#### Scenario: Manifest and icons are valid
- **WHEN** the manifest is loaded
- **THEN** every icon it names exists, a maskable icon of at least 512×512 px is present, and `display` is `standalone`

#### Scenario: Offline start shows the offline page
- **WHEN** the app was opened once and is then started without a connection
- **THEN** the app shell loads from the cache and the offline page explains what can still be done

#### Scenario: Health data is not cached by default
- **WHEN** the service worker handles an API response that carries user data
- **THEN** the response is not written to the cache

### Requirement: Today screen with one-tap marking
The app SHALL offer a Today screen listing everything due on the current day (intakes, therapy sessions, exercise sessions, measurements) and SHALL let the user mark each item with one tap, reachable in at most two taps from any page.

#### Scenario: Due items are listed and marked in one tap
- **WHEN** a signed-in user opens Today on a day with due intakes and sessions
- **THEN** every due item is listed with its time and state, and one tap on "done" stores that state for that item only

#### Scenario: Today is reachable in two taps
- **WHEN** the user is on any page at 375 CSS px
- **THEN** Today is reached in at most two taps

### Requirement: Actions done offline are queued and sent later
Daily-log marks made without a connection SHALL be kept on the device, shown as not yet sent, and sent when the connection returns; a conflict SHALL be shown to the user and never resolved silently.

#### Scenario: Offline mark is sent when online
- **WHEN** the user marks an intake as done while offline and the connection returns
- **THEN** the mark is sent once, the "not yet sent" label disappears, and the server holds exactly one mark

#### Scenario: Conflict is shown, not overwritten
- **WHEN** the queued mark conflicts with a different state stored on the server since
- **THEN** both states are shown and the user chooses; nothing is overwritten without that choice

### Requirement: Lab report from the phone camera
The lab import SHALL accept a photo taken with the phone camera or a PDF picked on the phone, and SHALL send it to the existing import review; no value SHALL be stored before the user confirms it.

#### Scenario: Photo goes to the import review
- **WHEN** the user takes a photo of a lab report from the import page on a phone
- **THEN** the file is uploaded to the import and the review screen opens with every proposed value unconfirmed

### Requirement: Reminders by push are opt-in and carry no health data
Web Push reminders SHALL be off by default, enabled per reminder type by the user, and their payload SHALL not contain substance names, doses, values or any other health data.

#### Scenario: No push without opt-in
- **WHEN** a user who has not opted in has a due item
- **THEN** no push subscription exists for that user and no push is sent

#### Scenario: Payload holds no health data
- **WHEN** a reminder push is sent
- **THEN** its payload holds only a count and a link into the app, and a test asserts that no substance name, dose or value is in it
