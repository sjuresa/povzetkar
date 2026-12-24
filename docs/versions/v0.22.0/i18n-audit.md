# POV-245 — Localisation string audit

New translation keys (planning protocol §1.3); Slovenian per `docs/guides/i18n-glossary.md`. Job toasts also use the
existing `admin.jobs.type.*` names, so the English job name changes (e.g. "generate topic briefing" → "Topic
Briefing"). The three roadmap titles in `sl.json` are translated as well.

| Key | EN | SL |
| --- | --- | --- |
| `common.summary` | Summary | Povzetek |
| `briefingDetail.unknownAuthor` | Unknown author | Neznan avtor |
| `briefingDetail.export.document.topic` | Topic | Tema |
| `briefingDetail.export.document.date` | Date | Datum |
| `briefingDetail.export.document.videoHighlight` | Executive Summary | Bistvo |
| `common.unknown` | Unknown | Neznano |
| `common.untitled` | Untitled Item | Element brez naslova |
| `common.user` | User | Uporabnik |
| `common.clearFilters` | Clear Filters | Počisti filtre |
| `common.thumbnail` | Thumbnail | Sličica |
| `common.sourceThumbnail` | Source thumbnail | Sličica vira |
| `common.tagline` | AI-Powered Intelligence Aggregator | AI zbiralnik informacij |
| `pagination.showingPage` | Showing page | Stran |
| `pagination.of` | of | od |
| `pagination.previous` | Previous | Prejšnja |
| `pagination.next` | Next | Naslednja |
| `errors.page.title` | A glitch in the matrix | Nekaj se je zalomilo |
| `errors.page.message` | Something went wrong while loading this page. Our team has been notified. | Pri nalaganju strani je šlo nekaj narobe. Ekipa je obveščena. |
| `errors.page.toDashboard` | Go to Dashboard | Pojdi na Nadzorno ploščo |
| `errors.page.refresh` | Try Refreshing | Poskusi osvežiti |
| `errors.boundary.title` | Something went wrong | Nekaj je šlo narobe |
| `errors.boundary.message` | An unexpected error has occurred and the application was unable to continue. | Prišlo je do nepričakovane napake in aplikacija ne more nadaljevati. |
| `errors.boundary.home` | Go to Home | Na začetno stran |
| `shell.brandLabel` | Povzetkar Dashboard | Povzetkar – Nadzorna plošča |
| `shell.live` | Live | V živo |
| `shell.stream` | Real-time Stream: {{status}} | Sprotni tok: {{status}} |
| `shell.connection.connected` | connected | povezan |
| `shell.connection.connecting` | connecting | povezovanje |
| `shell.connection.disconnected` | disconnected | brez povezave |
| `sources.detail.statusUpdated` | Status updated | Status posodobljen |
| `sources.detail.statusUpdateFailed` | Failed to update status | Statusa ni bilo mogoče posodobiti |
| `sources.detail.noItems` | No items found for this source yet. | Za ta vir še ni elementov. |
| `sources.detail.viewSummary` | View Summary | Poglej povzetek |
| `sources.detail.viewOriginal` | View Original | Odpri izvirnik |
| `sources.detail.visitSource` | Visit Source | Obišči vir |
| `sources.detail.itemsCached` | Items Cached | Shranjeni elementi |
| `sources.detail.description` | Description | Opis |
| `sources.detail.noDescription` | No detailed description available for this source. | Za ta vir ni podrobnega opisa. |
| `sources.detail.platform` | Platform | Platforma |
| `sources.detail.followers` | Followers | Sledilci |
| `sources.detail.recentItems` | Recent Content Items | Zadnji elementi |
| `sources.detail.column.item` | Item / Title | Element / naslov |
| `sources.detail.column.status` | Status | Status |
| `sources.detail.column.duration` | Duration | Trajanje |
| `sources.detail.column.published` | Published | Objavljeno |
| `sources.detail.column.actions` | Actions | Akcije |
| `audit.title` | System Audit | Revizijske sledi |
| `audit.subtitle` | Track all incoming API requests and system events. Use the filters to narrow down technical issues or trace user activities. | Spremljaj vse dohodne API zahtevke in sistemske dogodke. S filtri zoži tehnične težave ali sledi dejavnosti uporabnikov. |
| `audit.databaseState` | Database State | Stanje baze |
| `audit.entries_one` | {{formatted}} Entry | {{formatted}} zapis |
| `audit.entries_two` | (Slovenian plural form only) | {{formatted}} zapisa |
| `audit.entries_few` | (Slovenian plural form only) | {{formatted}} zapisi |
| `audit.entries_other` | {{formatted}} Entries | {{formatted}} zapisov |
| `audit.filters.title` | System Audit Filter | Filtri revizijskih sledi |
| `audit.filters.subtitle` | Search thru technical API request logs | Iskanje po tehničnih dnevnikih API zahtevkov |
| `audit.filters.collapse` | Collapse | Skrči |
| `audit.filters.refine` | Refine Search | Izpopolni iskanje |
| `audit.filters.userId` | User ID | ID uporabnika |
| `audit.filters.httpMethod` | HTTP Method | HTTP metoda |
| `audit.filters.anyMethod` | Any Method | Katera koli metoda |
| `audit.filters.statusCode` | Status Code | Statusna koda |
| `audit.filters.correlationId` | Correlation ID | Korelacijski ID |
| `audit.filters.tracePlaceholder` | Trace ID (Partial ok) | ID sledi (lahko delni) |
| `audit.filters.example` | e.g. {{value}} | npr. {{value}} |
| `audit.filters.apply` | Apply Filter | Uporabi filter |
| `audit.column.time` | Time | Čas |
| `audit.column.method` | Method | Metoda |
| `audit.column.path` | Path | Pot |
| `audit.column.status` | Status | Status |
| `audit.column.userId` | User ID | ID uporabnika |
| `audit.column.duration` | Duration | Trajanje |
| `audit.anonymous` | Anonymous | Anonimno |
| `audit.empty` | No audit logs found matching the criteria. | Ni zapisov, ki bi ustrezali pogojem. |
| `contentManagement.globalItems` | Global Items | Vsi elementi |
| `contentManagement.table.general` | General | Splošno |
| `contentManagement.modal.noAnalysis` | No analysis found for this item. | Za ta element ni analize. |
| `admin.users.total` | Total Users | Vsi uporabniki |
| `topics.form.removeSource` | Remove source | Odstrani vir |
| `topics.form.error_name_min` | Name must be at least 3 characters | Ime mora imeti vsaj 3 znake |
| `topics.form.quick_add.found` | Found: | Najden: |
| `topics.list.version` | Version | Različica |
| `dashboard.recently` | Recently | Nedavno |
| `profile.loading` | Loading profile... | Nalaganje profila ... |
| `profile.sessionIncomplete` | Session Incomplete | Nepopolna seja |
| `profile.sessionIncompleteDesc` | We couldn't retrieve your user details. Please try logging in again. | Tvojih uporabniških podatkov ni bilo mogoče pridobiti. Poskusi se prijaviti znova. |
| `profile.reauthenticate` | Re-authenticate | Ponovno se prijavi |
| `profile.standardProvider` | Standard | Standardna |
| `events.jobStarted` | Job Started: {{job}} | Opravilo se je začelo: {{job}} |
| `events.jobStartedDesc` | Processing information{{details}}... | Obdelava podatkov{{details}} ... |
| `events.jobCompleted` | Job Completed: {{job}} | Opravilo zaključeno: {{job}} |
| `events.jobCompletedDesc` | Successfully processed{{details}}. | Uspešno obdelano{{details}}. |
| `events.jobFailed` | Job Failed: {{job}} | Opravilo ni uspelo: {{job}} |
| `events.jobFailedDesc` | An error occurred while processing{{details}}. | Pri obdelavi je prišlo do napake{{details}}. |
| `events.orchestrationComplete` | Orchestration Complete | Orkestracija zaključena |
| `events.orchestrationFinished` | Orchestration finished | Orkestracija je končana |
| `events.orchestrationPreview` | Orchestration Preview | Predogled orkestracije |
| `events.previewFinished` | Preview finished | Predogled je končan |
| `system.roadmap_phases.0.title` | v1.0: RAG & Conversational Interface | v1.0: RAG in pogovorni vmesnik |
| `system.roadmap_phases.1.title` | v1.1: Expansion & Advanced Analytics | v1.1: Širitev in napredna analitika |
| `system.roadmap_phases.2.title` | v1.2: Content Creation & Refinement | v1.2: Ustvarjanje in izpopolnjevanje vsebin |
| `common.unknownError` | Unknown error | Neznana napaka |

Slovenian plural forms added for the existing key `briefingDetail.sourcesCount` (English unchanged):

| Count | SL |
| --- | --- |
| one | {{count}} analiziran vir |
| two | {{count}} analizirana vira |
| few | {{count}} analizirani viri |
| other | {{count}} analiziranih virov |

## POV-255 — Briefings switched off

Two new keys; no other UI text changed. The server's English `detail` is not shown (rule in `util/apiError.ts`):
the SPA maps the error code `BRIEFINGS_DISABLED` to a translated text.

| Key | EN | SL |
| --- | --- | --- |
| `errors.briefings_disabled` | Briefings are switched off. | Dnevni pregledi so izklopljeni. |
| `topics.form.trigger_modal.run_failed` | Failed to start the run. | Zagona ni bilo mogoče začeti. |
