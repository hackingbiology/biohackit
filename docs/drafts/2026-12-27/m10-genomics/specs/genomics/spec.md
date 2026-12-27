## MODIFIED Requirements

### Requirement: Accept genomic data including gVCF
The system SHALL accept genomic data in three forms and treat it as publishable data: (a) a raw genome file, a gVCF or a single-sample VCF; (b) a raw-data file of a consumer DNA provider (see "Import of consumer DNA test files" in `s01-spec-discovery`); (c) an interpreted result typed from a report the person holds (see "A result typed from a report is stored as reported"). A raw file SHALL be stored exactly as uploaded, with its size and SHA-256, under a generated name in the private store of the data directory, and SHALL stay private until the heightened consent for that file is given. The system SHALL NOT call variants from raw reads and SHALL NOT alter, re-sort, re-compress or annotate a stored file. A file that holds more than one sample SHALL be refused with the reason and nothing of it SHALL stay stored.

#### Scenario: gVCF stored and publishable
- **WHEN** a user provides a gVCF
- **THEN** the system stores it byte for byte with its size and SHA-256 and treats it as publishable data: private until the heightened consent for that file, public by default once it is given
- **AND** deep re-analysis (variant calling from raw reads) is out of scope

#### Scenario: Stored file equals the upload
- **WHEN** the owner downloads a file they uploaded and kept
- **THEN** the bytes received equal the bytes uploaded
- **AND** their SHA-256 equals the one recorded with the file

#### Scenario: File with several samples is refused
- **WHEN** a user uploads a VCF or gVCF whose header names more than one sample
- **THEN** the upload is refused with the reason in plain words
- **AND** no byte of the file, no observation and no result stays stored

### Requirement: Actionable interpretation focus
The system SHALL surface genomic interpretation limited to the actionable — pharmacogenomics (CYP metaboliser status; APOE) — while retaining the raw gVCF for sharing and export. "Actionable" SHALL mean exactly the genes present in the genomics catalogue (see "Catalogue rows carry a source and none is seeded uncited"). The system SHALL read from a file only the positions the catalogue lists, SHALL show no interpretation, note or count about any other position, gene or trait, and SHALL say on the results page that the rest of the file is stored and not interpreted. Every word shown about a genomic result SHALL be fixed, translated text chosen by code; no AI-generated text SHALL describe a genomic result in this capability.

#### Scenario: Actionable variant surfaced, raw retained
- **WHEN** an actionable pharmacogenomic variant is present
- **THEN** it can inform safety context
- **AND** non-actionable interpretation stays out of scope even though the raw gVCF is retained and shareable

#### Scenario: Position outside the catalogue is not interpreted
- **WHEN** a stored file holds a variant at a position the catalogue does not list
- **THEN** no result, note or count about that position is produced or shown
- **AND** the file is still stored whole and the results page says that only the listed genes are interpreted

#### Scenario: Words about a result are not written by AI
- **WHEN** a result is shown with its explanation
- **THEN** the explanation is the fixed sentence stored for that result term in the page's language
- **AND** a result term without a stored sentence is shown as the source writes it, with a note that no plain-language explanation exists yet

### Requirement: Public by default with heightened consent (incl. gVCF)
The system SHALL make genomic data — including the gVCF — public by default like other data, gated by an explicit heightened-consent step stating its identifiability, the exposure of biological relatives, and the effective irreversibility of publication. Until that step is completed for an item, the item SHALL be private: no public page, public API response, fork, export made for others or snapshot SHALL contain it or reveal that it exists. Once the step is completed, the items it covers SHALL be public without a further choice, and the owner SHALL be able to withhold any single result at that step or later (see "Consent can be withdrawn and results withheld at any time").

#### Scenario: Heightened consent before genomics goes public
- **WHEN** a user's genomic data (incl. gVCF) is set public
- **THEN** the system requires an explicit heightened-consent acknowledgment covering identifiability, relatives, and irreversibility
- **AND** once consented, the data is part of OpenData like other public data (see `analytics-and-open-data`)

#### Scenario: Nothing genomic is public before consent
- **WHEN** a user has stored a raw file and results and has given no consent
- **THEN** the public genomics view of that user answers as not found, exactly as for a user with no genomic data
- **AND** no public protocol view lists a genomic item of that user

#### Scenario: Public by default once consent is given
- **WHEN** the owner completes the consent for results and withholds nothing
- **THEN** every result the owner can see is in the public view without any further step

## ADDED Requirements

### Requirement: A genomic file is recognised by its content and a cited layout
The system SHALL decide what an uploaded file is from its content, never from its name or its declared type alone, and SHALL read it only with a layout registered in code: one for VCF and gVCF, and one for each consumer provider named in "Import of consumer DNA test files". Each registered layout SHALL name the source it was written from, with a URL or repository path, a version or commit and a retrieval date; a layout without that citation SHALL NOT be registered. The system SHALL refuse, with the reason and storing nothing: a file that matches no layout; a compressed archive that holds anything other than one data file; and a file whose decompressed size or line length exceeds the configured limits. A refusal SHALL say what was found in plain words and SHALL NOT repeat content of the file.

#### Scenario: Format recognised from content, not from the name
- **WHEN** a gVCF is uploaded under a name ending in `.txt`, and a plain text file is uploaded under a name ending in `.vcf`
- **THEN** the first is recognised as a gVCF
- **AND** the second is refused as unsupported and nothing of it stays stored

#### Scenario: Layout without a citation is not registered
- **WHEN** a layout is added to the code without its source, version or retrieval date
- **THEN** the registry refuses it and the test suite fails naming the layout

#### Scenario: Archive with more than one file is refused
- **WHEN** a compressed archive that holds two files is uploaded
- **THEN** it is refused with the reason and nothing is extracted or stored

#### Scenario: Content larger than the limit stops the scan
- **WHEN** the decompressed content of a file passes the configured size limit, or one line passes the configured length limit, while the file is scanned
- **THEN** the scan stops and the file is marked failed with that reason
- **AND** no observation or result of that file is kept

### Requirement: Large files upload in parts and can resume
The system SHALL accept a file in numbered parts inside an upload session owned by the uploading user, SHALL accept a repeated part without duplicating data, SHALL report which parts it holds so that an interrupted upload can continue, and SHALL assemble the file only when every part is present and the total size equals the size declared at the start. An upload session SHALL require the owner's declaration that the file comes from their own sample. A session that is not completed SHALL be deleted with all its bytes after a configured time, and the page SHALL state that time before the upload starts. The system SHALL also offer a command that imports a file from a local path for an instance run on the person's own machine, under the same recognition, scan, review and consent rules. In demo mode the system SHALL refuse an upload session and SHALL offer only the example files of the demo dataset.

#### Scenario: Upload resumes after an interruption
- **WHEN** the connection drops after some parts were sent and the page asks for the state of the session
- **THEN** the answer lists the parts already held
- **AND** after the missing parts are sent and the upload is completed, the stored file has the size and SHA-256 of the original

#### Scenario: A part sent twice is stored once
- **WHEN** the same numbered part is sent a second time
- **THEN** it is accepted and the assembled file contains it once

#### Scenario: Upload without the own-sample declaration is refused
- **WHEN** an upload session is requested without the declaration that the file is from the owner's own sample
- **THEN** the session is refused and no part can be sent

#### Scenario: Unfinished upload expires
- **WHEN** an upload session is not completed before its stated time
- **THEN** its parts are deleted and the session answers as not found

#### Scenario: Upload is refused in demo mode
- **WHEN** a visitor signed in as a demo user starts an upload session on a demo instance
- **THEN** the session is refused with a plain message
- **AND** the page offers to load the example file of that demo user instead

#### Scenario: Import from a local path
- **WHEN** the person who runs the instance imports a file for a user with the import command
- **THEN** the file is recognised, scanned and left waiting for that user's review exactly as an uploaded file would be

### Requirement: A file is kept only after the owner's review
After a file is recognised, the system SHALL scan it in a background job and SHALL then show the owner what was read: the kind of file, the provider or program named in the file, the sample name written in the file, the reference build with the evidence for it, how many catalogued positions were read and how many were not, and which genes would get a result. The file SHALL count as stored only after the owner confirms; until then it SHALL be private, SHALL NOT be publishable and SHALL expire after a configured time stated on the page. The review summary SHALL NOT show the result of a gated gene. The scan SHALL be safe to run more than once and SHALL give the same observations and results for the same file and the same catalogue. A failed scan SHALL state its reason and SHALL keep no partial observation.

#### Scenario: Review before keeping
- **WHEN** the scan of an uploaded file finishes
- **THEN** the owner sees what was read and is asked to keep or discard the file
- **AND** no consent can be given for the file before the owner has kept it

#### Scenario: Discarded file leaves nothing
- **WHEN** the owner discards a file at the review
- **THEN** its bytes, its observations and its results are deleted

#### Scenario: Same file, same result
- **WHEN** the same file is scanned twice with the same catalogue
- **THEN** the two scans give identical observations and identical results

#### Scenario: Scan interrupted by a stop runs again
- **WHEN** the application stops while a file is being scanned and is started again
- **THEN** the scan runs again from the start and the file ends with one set of observations and results, the same as an uninterrupted scan gives

### Requirement: Catalogue rows carry a source and none is seeded uncited
The system SHALL keep what it interprets as catalogue rows: genes; variants with their identifiers and their coordinates and alleles per reference build; named alleles with the variants that define them; the phenotype given for each pair of alleles; and links between a gene and a substance of the registry. Each row SHALL carry a mandatory source (name, version, licence, URL, retrieval date). The system SHALL ship no catalogue row without a cited source whose licence allows it, SHALL load catalogue rows only through the seed loader, and SHALL compute a fingerprint of the whole catalogue that every derived result records. The catalogue and its sources SHALL be readable by anyone without sign-in. With an empty catalogue the system SHALL still accept, keep and publish files and typed results and SHALL say that no interpretation is available.

#### Scenario: No catalogue row without a source
- **WHEN** a seed row for a gene, a variant, an allele, a phenotype or a gene-to-substance link lacks its source name, licence, URL or retrieval date
- **THEN** the loader refuses the whole file and names the row
- **AND** nothing from that file is written

#### Scenario: Fresh install has an empty catalogue
- **WHEN** the system is installed and no seed file was loaded
- **THEN** the catalogue lists no gene and the results page says that no interpretation is available yet
- **AND** a file can still be uploaded, kept and, with consent, published

#### Scenario: A change of the catalogue changes its fingerprint
- **WHEN** a catalogue row is added or changed by a seed load
- **THEN** the fingerprint of the catalogue differs from the one before
- **AND** loading the same seed files again leaves it unchanged

#### Scenario: Catalogue is public
- **WHEN** a visitor who is not signed in reads the catalogue
- **THEN** each gene, variant, allele, phenotype and gene-to-substance link is listed with its source

### Requirement: Genotypes at catalogued positions are read without guessing
For each catalogued position and each file the system SHALL record one observation with one status: read, with its two alleles; covered by a reference block of a gVCF; no call; removed by the file's own filter; absent from a file that lists only differences from the reference; not covered by the file; reference allele different from the catalogue's for the stated build; or written in a form the layout cannot map. Only the first two statuses SHALL count as read. The system SHALL NOT treat a missing position as equal to the reference, SHALL NOT convert a position from one reference build to another, SHALL NOT apply a quality threshold unless it is stored with a cited source, and SHALL keep the quality fields of a read position as the file writes them and show them without a judgement. When the reference build of a file cannot be established from its content, every position of that file SHALL be recorded as not read for that reason.

#### Scenario: Position inside a reference block counts as read
- **WHEN** a catalogued position lies inside a reference block of a gVCF that passed the file's filter
- **THEN** the observation is recorded as covered by a reference block and counts as read

#### Scenario: Missing position in a variants-only file is not read as reference
- **WHEN** a catalogued position has no record in a VCF that lists only differences from the reference
- **THEN** the observation is recorded as absent from a variants-only file and does not count as read

#### Scenario: No-call and filtered records are not read
- **WHEN** the record at a catalogued position is a no call, or did not pass the file's own filter
- **THEN** the observation records that status and does not count as read

#### Scenario: Reference allele mismatch
- **WHEN** the reference allele a file gives at a catalogued position differs from the catalogue's for the build the file states
- **THEN** the observation is recorded as a reference mismatch and does not count as read
- **AND** the review summary warns that the file may use another reference build

#### Scenario: Build not established
- **WHEN** nothing in a file establishes its reference build
- **THEN** every position is recorded as not read for that reason
- **AND** the result of every gene for that file is `not_determinable` with that reason

#### Scenario: No quality threshold is invented
- **WHEN** a read position carries quality fields in the file and no cited threshold is stored
- **THEN** the observation counts as read and the quality fields are shown as written
- **AND** no rule of the system marks the observation as reliable or unreliable

### Requirement: A derived result states how far it goes
For each catalogued gene and each kept file the system SHALL derive one result by code, from the observations and the catalogue alone, with one of three statuses. `determined`: every catalogued position of the gene was read and exactly one pair of catalogued alleles explains the genotypes; the result names the pair and the phenotype the cited table gives for it. `partial`: at least one catalogued variant was read as present but no single pair can be named, because positions were not read, because several pairs explain the genotypes, or because no catalogued pair does; the result names the variants found and the alleles the catalogue links them to. `not_determinable`: no catalogued variant was read as present and no pair can be named; the result gives the reason. When several pairs explain the genotypes the system SHALL list every candidate pair, SHALL NOT choose among them and SHALL NOT assume phase. A gene the catalogue marks as defined in part by copy-number or structural alleles, or as not derivable from files, SHALL get no `determined` result from a file. A pair that the cited phenotype table does not list SHALL be shown without a phenotype. Every result SHALL carry its limits in plain words (only the alleles in the catalogue are considered; positions outside the catalogue are not examined; which positions were not read), the file it came from, the catalogue fingerprint and its sources. A stored result SHALL NOT change when the catalogue changes: it SHALL be marked as derived with an earlier catalogue and replaced only when the owner asks for a new scan. When results derived from two files of the same owner differ for a gene, the system SHALL show both with their files and a notice that they differ, and SHALL NOT merge them or prefer one.

#### Scenario: One pair explains the genotypes
- **WHEN** every catalogued position of a gene was read and exactly one pair of catalogued alleles explains the genotypes
- **THEN** the result is `determined` and names that pair and the phenotype of the cited table
- **AND** it lists its limits, its file, the catalogue fingerprint and its sources

#### Scenario: Several pairs explain the genotypes
- **WHEN** more than one pair of catalogued alleles explains the genotypes read
- **THEN** the result is `partial`, lists every candidate pair and names no single pair and no phenotype

#### Scenario: Variant found but positions missing
- **WHEN** one catalogued variant of a gene was read as present and other catalogued positions of that gene were not read
- **THEN** the result is `partial`, names the variant found and the alleles the catalogue links it to, and lists the positions that were not read

#### Scenario: Nothing read for a gene
- **WHEN** no catalogued position of a gene was read
- **THEN** the result is `not_determinable` with the reason, and no allele or phenotype is named

#### Scenario: Gene with structural alleles is not determined from a file
- **WHEN** the catalogue marks a gene as defined in part by copy-number or structural alleles
- **THEN** no file gives a `determined` result for that gene
- **AND** the result says that such alleles are not assessed and that a result typed from a laboratory report can be stored instead

#### Scenario: Pair without a phenotype row
- **WHEN** exactly one pair explains the genotypes and the cited phenotype table has no row for it
- **THEN** the result names the pair and states that the cited table gives no phenotype for it

#### Scenario: Stored result does not change silently
- **WHEN** the catalogue changes after a result was stored
- **THEN** the stored result is unchanged and is marked as derived with an earlier catalogue
- **AND** a new scan is offered, and the result is replaced only after the owner asks for it

#### Scenario: Results from two files differ
- **WHEN** an owner has kept two files and their results for the same gene differ
- **THEN** both results are shown, each with its file, and a notice says that they differ
- **AND** neither is hidden, merged or marked as the correct one

### Requirement: A result typed from a report is stored as reported
The system SHALL let the owner enter an interpreted result from a report: the gene, the genotype or diplotype text and the phenotype text exactly as the report writes them, the laboratory or provider, the method, the report date and, optionally, the report file, which is stored privately and is not parsed. The system SHALL link the entry to a catalogue gene and phenotype only when the text equals a catalogued name or term, SHALL otherwise keep it as text marked as stored and not interpreted, and SHALL never alter, complete or translate the reported text. A typed result SHALL have the validation states of a lab result. When a typed result and a derived result for the same gene differ, the system SHALL show both with their provenance and a notice that they differ, and SHALL NOT merge them or prefer one.

#### Scenario: Reported result stored with provenance
- **WHEN** the owner types a result with gene, genotype text, phenotype text, laboratory, method and date
- **THEN** it is stored with exactly those texts and its provenance, in the validation state of an entered value

#### Scenario: Reported gene not in the catalogue
- **WHEN** the owner types a result for a gene the catalogue does not list
- **THEN** the entry is stored as text and marked as stored and not interpreted
- **AND** it is never used for the safety context

#### Scenario: Reported and derived results differ
- **WHEN** a typed result and a result derived from a file exist for the same gene and name different phenotypes
- **THEN** both are shown with their provenance and a notice that they differ
- **AND** neither is hidden, merged or marked as the correct one

### Requirement: Heightened consent is explicit, recorded and personal
The heightened consent SHALL be a step of its own, never part of the upload form, in which the owner ticks four statements that are each unticked when the step opens — this data identifies me; it reveals information about my biological relatives; publication cannot be undone once the data is copied; this is my own data — and types their username. The statement text SHALL be served by the system with a version and a hash, in the owner's language where an approved translation exists. The consent record SHALL store the version, the language and the hash of the text shown, the four acknowledgments, the time and the scope, and SHALL never be changed or deleted except by account erasure. One consent SHALL cover the interpreted results and the genomic items of the owner's protocols; one consent per raw file SHALL cover that file and SHALL name it by its size and SHA-256. Before a consent for a raw file is given, the step SHALL show the sample name written in the file and SHALL say that the file is published exactly as it is, including any text the laboratory or the provider wrote in it. A consent SHALL be given only by the account owner in a signed-in session of that account: no manager, token or agent SHALL be able to give it. A consent sent against a statement version that is not the current one SHALL be refused. On an instance that is not in demo mode, a consent SHALL be refused until the current statement version has been marked as approved for that instance.

#### Scenario: A statement left unticked refuses the consent
- **WHEN** the owner submits the consent step with one of the four statements not ticked, or without the typed username
- **THEN** no consent is recorded and the page names what is missing
- **AND** nothing becomes public

#### Scenario: Consent for a raw file names the file
- **WHEN** the owner gives the consent for a raw file
- **THEN** the step shows the size and SHA-256 of that file, and the sample name written in it, before the owner confirms
- **AND** it says that the file is published exactly as it is
- **AND** the record covers that file only

#### Scenario: Stale statement is refused
- **WHEN** a consent is sent with the version or hash of a statement that is no longer the current one
- **THEN** it is refused and the current statement is shown again

#### Scenario: Consent cannot be given through a manager or a token
- **WHEN** a request to give a consent comes from anyone or anything other than the owner's own signed-in session
- **THEN** it is refused and no consent is recorded

#### Scenario: Statement not approved on a real instance
- **WHEN** an instance that is not in demo mode has no approved statement version and an owner tries to give a consent
- **THEN** the consent is refused with a plain message that publication of genetic data is not open yet on this instance
- **AND** files and results can still be stored privately

#### Scenario: Consent is recorded with what was shown
- **WHEN** a consent is given
- **THEN** the record holds the scope, the statement version, language and hash, the four acknowledgments and the time
- **AND** the owner can read the list of their consent records

### Requirement: Consent can be withdrawn and results withheld at any time
The owner SHALL be able to withdraw a consent at any time, and to withhold the result of any single gene while the consent for results stands. A withdrawal SHALL take effect at once on this instance: the items leave the public pages, the public API, the raw download and every later snapshot, and the system SHALL state that copies already made by others are outside its control. Where a result is withheld while a raw file of the same owner is public, the system SHALL explain that the result can still be worked out from the public file. A withdrawal SHALL be stored as a new record, and earlier records SHALL stay.

#### Scenario: Withdrawal hides the data at once
- **WHEN** the owner withdraws the consent for a raw file
- **THEN** the next request for its public download answers as not found and the public view no longer lists it

#### Scenario: Withdrawal states what cannot be recalled
- **WHEN** the owner starts or completes a withdrawal
- **THEN** the system states that copies already made by others cannot be recalled

#### Scenario: Withheld result with a public file is explained
- **WHEN** the owner withholds the result of a gene while one of their raw files is public
- **THEN** the result leaves the public view
- **AND** the page explains that the result can still be worked out from the public file

#### Scenario: Consent history is kept
- **WHEN** a consent is given, withdrawn and given again
- **THEN** the owner's list of consent records holds the three records in order, each with its time

### Requirement: Genomic items of a protocol follow the genomics consent
An intervention or a measure flagged as genomic SHALL appear in the public view of a published protocol only while its owner's consent for results is in effect, decided at the time the view is read, and SHALL be absent otherwise, whatever was chosen when the protocol was published. A fork SHALL NOT copy a genomic item (see `protocols`).

#### Scenario: Genomic item hidden without consent
- **WHEN** a published protocol has a genomic item and its owner has given no consent for results
- **THEN** the public view of the protocol does not list that item

#### Scenario: Genomic item shown after consent
- **WHEN** the owner of that protocol gives the consent for results and the item is not withheld
- **THEN** the public view of the protocol lists the item without the protocol being published again

#### Scenario: Withdrawal hides the genomic item without republishing
- **WHEN** the owner later withdraws the consent for results
- **THEN** the next read of the public view no longer lists the item

#### Scenario: Fork still leaves genomic items out
- **WHEN** a user forks a published protocol whose genomic item is public
- **THEN** the copy does not contain the genomic item

### Requirement: Public genomic data and raw download
For a user with a consent in effect the system SHALL offer, without sign-in and rate limited, a public view of the results that the consent covers and that are not withheld, each with its status, its limits and its sources, and a list of the raw files covered, each with its kind, size, SHA-256, reference build and upload date; and SHALL serve each such file exactly as uploaded. A user with nothing public SHALL answer as not found. The public view SHALL carry no file name given by the owner, no e-mail address and nothing outside the consent. The number of raw downloads served at the same time SHALL be limited, so that downloads cannot stop the application from answering other requests.

#### Scenario: Public view lists only what the consent covers
- **WHEN** an owner has given the consent for results, withheld one gene, and given the consent for one of two raw files
- **THEN** the public view lists the results except the withheld gene, and that one file
- **AND** it shows no file name given by the owner

#### Scenario: Public raw file is byte-identical
- **WHEN** a visitor downloads a public raw file
- **THEN** the bytes received have the SHA-256 shown in the public view

#### Scenario: User with nothing public is not found
- **WHEN** the public view is requested for a user who has no consent in effect, or who does not exist
- **THEN** both requests get the same not-found answer

#### Scenario: Too many downloads at once
- **WHEN** the configured number of raw downloads is already being served and another one is requested
- **THEN** the new request is refused with a message to try again later
- **AND** other pages and API calls keep answering

### Requirement: Safety context describes and never prescribes
When a stored result of the owner — a derived result that is `determined` or `partial`, or a typed result linked to a catalogued phenotype — relates, through a catalogued link between a gene and a substance, to a substance of one of the owner's protocols, the system SHALL show the gene, the result, the substance and the cited guideline with a link to it, and SHALL offer the same data to `safety-guardrails` and `dashboards-and-doctor-view` through a read-only function. It SHALL NOT state or suggest a dose, a change of dose, or a substance to take or to stop, and SHALL say that the information is for a conversation with a physician. A link SHALL exist only as a catalogue row with a source. A substance SHALL be matched only through its record in the substance registry, never by its name.

#### Scenario: Result related to a substance in the protocol
- **WHEN** the owner has a `determined` result for a gene and a protocol with a substance that a catalogue row links to that gene
- **THEN** the results page shows the gene, the result, the substance and the cited guideline with its link

#### Scenario: No dose or instruction in the safety context
- **WHEN** a safety context entry is shown anywhere
- **THEN** it contains no dose, no change of dose and no instruction to take or stop a substance
- **AND** it says that the information is for a conversation with a physician

#### Scenario: No link without a catalogue row
- **WHEN** no catalogue row links a gene to a substance of the owner's protocols
- **THEN** no safety context entry is shown for that gene and substance

#### Scenario: Substance matched by registry record only
- **WHEN** a protocol names a substance as free text that is not resolved to a registry record
- **THEN** no safety context entry is produced for it, even if its name equals the name of a linked substance

### Requirement: A gated result is shown only after its owner asks
The catalogue SHALL be able to mark a gene as gated. The result of a gated gene SHALL be derived and stored like any other, SHALL be hidden from its owner behind a short explanation of what the result is about and a control to show it, SHALL be shown only after the owner uses that control, and SHALL stay out of every public view until then. The owner's choice SHALL be recorded and the owner SHALL be able to hide the result again.

#### Scenario: Gated result hidden until asked
- **WHEN** a result exists for a gated gene and the owner has not asked to see it
- **THEN** the results page shows the explanation and the control, and not the result

#### Scenario: Gated result not public before its owner has seen it
- **WHEN** the owner has given the consent for results and has not asked to see the result of a gated gene
- **THEN** the public view does not list that result

### Requirement: Genomic data in erasure and personal export
Account erasure with the choice to delete everything SHALL delete every raw file, typed result, report file, observation, derived result, visibility choice and consent record of the account, and its notice SHALL list genomic data. The choice that keeps de-identified data for research SHALL never keep genomic data. The owner SHALL be able to download each stored raw file and their results at any time, whether they are public or not.

#### Scenario: Erasure removes genomic files and records
- **WHEN** an owner with a kept raw file, results and consent records erases their account with the choice to delete everything
- **THEN** the file is removed from the private store and no genomic row of that account remains
- **AND** the public view of that user answers as not found

#### Scenario: Keep-for-research never keeps genomic data
- **WHEN** the erasure notice describes the choice that keeps de-identified data for research
- **THEN** it states that genetic data is not kept under that choice

#### Scenario: Owner downloads their own file while it is private
- **WHEN** an owner who has given no consent downloads their kept raw file
- **THEN** the file is served to that owner and to nobody else

### Requirement: The consent step and the results are understandable and operable by everyone
The genomics pages SHALL meet WCAG 2.2 level AA and SHALL be usable at a width of 320 CSS px. In the consent step each statement SHALL be the visible label of its own control, the controls SHALL be reachable and operable with the keyboard alone, a refusal SHALL be announced and SHALL name the control concerned, and no time limit SHALL apply. Each result SHALL be explained in one plain sentence, and a status SHALL never be shown by colour alone. Text that is not available in the page's language SHALL be shown in English and marked as English for assistive technology. Gene and allele names SHALL be shown as the source writes them and SHALL NOT be translated.

#### Scenario: Consent with keyboard and screen reader
- **WHEN** a person completes the consent step using only the keyboard with a screen reader
- **THEN** each statement is announced as the name of its checkbox, each is unticked at the start, and the typed confirmation has a visible label
- **AND** a refusal moves focus to a message that names what is missing

#### Scenario: Statement in the owner's language or marked as English
- **WHEN** the consent step is opened in a language that has no approved translation of the statement
- **THEN** the statement is shown in English and marked as English
- **AND** the consent record stores English as the language of the text shown

#### Scenario: Result explained in one sentence
- **WHEN** a result with a stored explanation is shown
- **THEN** one plain sentence says what the result means, next to the term as the source writes it

#### Scenario: Status is not shown by colour alone
- **WHEN** a result or a file state is shown
- **THEN** its status is written as text, and the page can be read at a width of 320 CSS px without horizontal scrolling
