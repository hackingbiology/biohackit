## ADDED Requirements

### Requirement: A catalog of interventions with permanent addresses
The system SHALL hold a public catalog of interventions (substances, combinations, practices, procedures, avoidances, comparisons), each with one permanent address, its source, its names and its kind. The kind SHALL come from a reviewed table and SHALL be `unknown` where the table does not decide.

#### Scenario: One permanent address per entry
- **WHEN** an entry changes its name or its text in a later release
- **THEN** it keeps its address
- **AND** a second entry with the same source and slug is refused

#### Scenario: A kind is never guessed
- **WHEN** an entry belongs to a mixed category and has no line of its own in the table
- **THEN** its kind is `unknown` and the release report lists it

### Requirement: Repeatable dated releases
The system SHALL import a source as a dated release identified by the hash of its content, SHALL keep every version of an entry, and SHALL NOT delete an entry that the source withdraws. The import SHALL use no AI.

#### Scenario: The same file changes nothing
- **WHEN** a file with the hash of the last release is imported
- **THEN** no row is written

#### Scenario: A changed review keeps its old version
- **WHEN** a release holds a new text for an entry
- **THEN** a new version becomes the current one
- **AND** the old version stays readable with its own findings, markers and citations

#### Scenario: A withdrawn review stays readable
- **WHEN** an entry is missing from a valid release
- **THEN** it is marked withdrawn, and its last version is shown with a sentence that says so

#### Scenario: A broken file writes nothing
- **WHEN** a line is not valid, or more than 5% of the live entries are missing and the operator did not accept it
- **THEN** the import stops with the reason and writes nothing

#### Scenario: An unknown shape is kept whole and reported
- **WHEN** a review does not have the expected sections or level headings
- **THEN** its text is stored whole, no finding is derived from it, and the release report lists it

### Requirement: Findings keep the source's level
The system SHALL store each benefit and risk with the level, the conflict mark and the text the source gave, and SHALL NOT compute, merge or change a level.

#### Scenario: Levels are those of the source
- **WHEN** a benefit stands under "Medium" and is marked "Conflicted"
- **THEN** it is stored and shown as medium and conflicted, as given by that source

#### Scenario: A level is readable without colour
- **WHEN** a page shows a level
- **THEN** the level is written as a word

### Requirement: The catalog can be browsed from every side
The system SHALL let anyone go from a category, an effect, a marker or a study to the entries that hold it, and from an entry to each of them, without an account.

#### Scenario: From a category to an entry and back
- **WHEN** a visitor opens a category and then an entry
- **THEN** the entry links to its category, its markers, its studies and its history

#### Scenario: From an effect to the interventions
- **WHEN** a visitor searches a benefit or a risk
- **THEN** the page lists the entries that report it, each with its level

#### Scenario: From a marker to the interventions
- **WHEN** a visitor opens a marker
- **THEN** the page lists the entries that name it, each with the reason the source gives

#### Scenario: One study leads to every entry that cites it
- **WHEN** two entries cite the same PubMed id
- **THEN** the study exists once and leads to both

#### Scenario: Lists stay constant as the catalog grows
- **WHEN** the catalog holds ten times more entries
- **THEN** a page of a list needs the same number of queries

### Requirement: Attribution and safety of outside text
The system SHALL show, with every text of a source, the source, its licence, the link to the original and the review date, and SHALL treat that text as untrusted.

#### Scenario: Every text carries its source
- **WHEN** a page or an answer of the API holds text of Evipedia
- **THEN** it names Evipedia and Forever Healthy, CC BY 4.0, the link and the review date

#### Scenario: Outside text cannot run code
- **WHEN** a review holds HTML, a script or a link that is not `https`
- **THEN** the page shows none of them as active content

### Requirement: Codes and names need agreement
The system SHALL write a compound code for an entry only when its main name and at least one other name lead to the same single compound and no other name leads to a different one. A name SHALL resolve without a reviewer only when it is the main name of one entry, or when two independent sources give it for the same compound; the acceptance by rule and both sources SHALL be stored.

#### Scenario: A code needs two names that agree
- **WHEN** only the main name leads to a compound, or two names lead to different compounds
- **THEN** no code is written and the case goes to the review list with what was found

#### Scenario: A plant has no compound code
- **WHEN** no name of an entry leads to a compound
- **THEN** the entry is complete without a code and the page says so

#### Scenario: A shared name does not resolve
- **WHEN** a name belongs to two entries, or the source marks it ambiguous
- **THEN** it does not resolve by rule and the entries are shown as candidates

#### Scenario: A name confirmed by two sources resolves
- **WHEN** Evipedia and Wikidata give the same name for the same compound, and no other entry holds it
- **THEN** the name resolves, marked as accepted by rule with both sources

#### Scenario: Staff see the codes that did not agree
- **WHEN** a staff reviewer opens `/substances/review`
- **THEN** the page lists the entries whose names did not agree on one compound, and those whose compound another substance holds too, each with a link to the entry, the outcome in plain words, what each name gave, the code if there is one, the date and the other substances with the same compound
- **AND** the list is read only and in pages, says in words when it is empty or cannot be loaded, and is never shown to a person who is not staff

### Requirement: The catalog is linked at each start without a service
`manage.py link_substances --offline` SHALL run only the steps that need no outside service: a substance and its names for each live substance entry, the names accepted by rule, and the biomarkers of the marker rows. It SHALL print the counts of these steps, SHALL ask nothing to PubChem or Wikidata, and SHALL refuse `--dir` and `--limit`, writing nothing. Staging SHALL run it at each start, after the migrations and before the demo data are loaded; it SHALL NOT download the catalog at the start.

#### Scenario: Substances are linked without the network
- **WHEN** `link_substances --offline` runs on a loaded catalog while no network call is possible
- **THEN** each live substance entry has a substance with its names, and the counts are printed
- **AND** a second run creates no substance, adds no name and changes no row
- **AND** with an empty catalog it writes nothing and succeeds
- **AND** when it fails while staging starts, its error is printed, the demo data are still loaded and the site is served

### Requirement: A marker is linked to a biomarker only by a reviewed name
The system SHALL link a marker row to a biomarker only when the whole marker, after case and spacing are made equal, is a reviewed name of exactly one biomarker. Every other row SHALL stay as the source wrote it, without a link. A name SHALL count as reviewed by the time of its review, also after the account of the reviewer is erased. No name SHALL be seeded.

#### Scenario: A marker is linked only by a reviewed name
- **WHEN** marker rows hold a reviewed name, a name nobody reviewed, a name close to a reviewed one, two names in one row, and a name reviewed for two biomarkers
- **THEN** only the first is linked, and the text of every row is unchanged
- **AND** a link whose name is deleted or becomes shared is removed at the next import of a new release or the next `link_substances`

### Requirement: An entry shows its codes and its history, and starts a protocol draft
The system SHALL show on the page of an entry the codes that its linked substance holds, each with its source, its date and whether it is provisional; SHALL list every stored version and open the text of each; and SHALL offer, only for a live entry with a linked substance, a new protocol draft that holds the name of the entry and nothing else. The list of substances SHALL link each substance to its entries.

#### Scenario: Codes carry their source and date
- **WHEN** the linked substance of an entry holds codes
- **THEN** each code is shown with its system, its source, the day it was taken and, in words, whether it is provisional
- **AND** a source is a link only when it is an `https` address
- **AND** an old version says that the codes are those of today
- **AND** without a code a neutral sentence is shown, and "No single compound" only when the API says so

#### Scenario: An old version is readable from the entry
- **WHEN** a visitor opens an old version from the history of an entry
- **THEN** the page shows its old text, says that it is an old version and of which date, and links to the current one
- **AND** a version number that is not valid or not stored gives the message that the page does not exist

#### Scenario: An entry starts a protocol draft
- **WHEN** a person chooses "Add to a protocol" on a live entry with a linked substance
- **THEN** the form of a new protocol opens with one intervention that holds only the name of the entry, without amount, unit or schedule
- **AND** nothing is saved until the person submits the form
- **AND** if the name cannot be read, the form is empty and a sentence says so
- **AND** an entry that is withdrawn or has no linked substance does not offer it
