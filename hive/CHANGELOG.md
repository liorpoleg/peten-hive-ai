## Unreleased

### Fixes 🩹

- allow editing event categories from a dedicated menu, not only from within event edit
- create PS program users with status Present so they appear correctly in the mentor page
- allow Grafana admins to log in with the password set via `HIVE_GRAFANA_ADMIN_PASSWORD`

## 7.2.0

### Breaking 🔨
- external schedule *requires* event IDs so sync works correctly

### Enhancements ➕
- allow non-LDAP authentication for segel users in LDAP mode
- allow to change from LTR to RTL

### Fixes 🩹

- show the event subject in the tooltip, so it's visible on short events in external mode
- allow generating the daily review in external schedule mode
- don't get stuck on an empty page after resolving the last help on a page
- raise a clear ProtectedError instead of crashing with RecursionError when deleting a program that still has linked users
- always show room names in the same order in day view
- don't allow date param for students in schedule
- don't allow admins to view author-only chats not created by them
- mentees now show properly in staff form
- show module queues before module exercises in queue item select
- powersync self-compacts via cron

## 7.1.0

### Enhancements ➕

- allow to configure `hide_details_in_review` for event categories
- re-add indicator for non-existing subject
- add link to module from events with configured lesson
- add link to subject from events with configured lesson, that are long enough
- add zoom in / zoom out buttons, to help view short events

### Fixes 🩹

- show "Generate Daily Review" button even in external schedule mode
- don't create default lesson for non-existing lesson, when loading schedule from ics file

## 7.0.1

### Fixes 🩹

- fix exercise previews not being shown after migrating to ClosableDialog

## 7.0.0

### Breaking 🔨

- event colors and default event types were replaced with event categories. 
  to upgrade, run `python scripts/upgrade/upgrade_to_7.0.py`
- Calendar now requires your SSL certificate to be trusted by your OS/Browser.
- Updated postgres to version 18. If upgrading an existing hive, make sure to take the following steps:
    1. **BACK UP EVERYTHING**
    2. run `./manage_hive.py backup_db [filename]`, keep the file safe
    3. delete the DB folder
    4. without running updates or migrations yet, start the new version of hive with  `./manage_hive.py start`
    5. load with `./manage_hive.py load_db [filename]`
    6. run the update script `./manage_hive.py update`
- showing lesson names in daily review is now configured per-category.

### Enhancements ➕

- New internal calendar! To keep using old calendar, set HIVE_SCHEDULE_MODE to "external"
- allow to provide an override env file instead of replacing the entire env file.
- add HIVE_LDAP_SEARCH_FILTER env var to allow non-Active Directory LDAP servers.
- added more metrics for the DB\Cache layer, with a new grafana dashboard.
- all dialogs can now be closed with ESC and clicking on the backdrop.
- added OTEL stack for observability, configurable via env, disabled by default.

## 6.4.0

### Enhancements ➕

- allow to filter exercise fields by student, not only group
- add loading animation to delete buttons

### Fixes 🩹

- fix order of queue items in daily review - avoid negative indexes

## 6.3.0

### Enhancements ➕

- allow using `date` in query parameters of schedule to have permanent links to specific days
- optimize rerenders caused by user data - select only relevant data in each place
- optimize expanding module's exercise list
- support "Notify students" for students not currently on the exercise - add checkbox for currently/ever on the exercise and optional classes selection
- change repond button text and tooltip to explain clicking it lets others know you're checking that
- Staff and Student's notifications are now cleared when they look at a new notification instead of it remaining until being clicked.
- Allow loading user dashboards from a given directory, configured by env. The directory is read every 10 seconds.

### Fixes 🩹

- fixed hanich seeing same field response multiple times when he's in more than one group configured for that field
- going to next/previous day will now also update the select date in "go to date"
- duplicating an exercise field now correctly updates `fields.json` with the new (duplicated) field
- added READ_ENV_FILE env var to fix running `manage.py shell` manually and not reading `.env`
- the `check_in.pyw` script now considers which session the request is from - fixing students incorrectly deteced as active or having wrong hostname on some situations
- the check in component now only updates the hostname when the session is active - fixing wrong hostnames on some situations
- remove unnecessary user query in `students` page
- remove 1 minute delay in schedule events

## 6.2.0

### Enhancements ➕

- don't show disabled items in queue matrices

### Fixes 🩹

- fixed cadvisor container mount permissions on some linux distros
- fixed non admins not receiving help browser notifications (because of backend filters ordering)
- show the user's queues first, and not all user queues first

## 6.1.1

### Fixes 🩹

- fixed browser notifications behavior change from 6.1.0 - getting _browser_ notifications on opening hive for the _hive_ notifications from when hive was closed
- fix setting only a single lesson per subject - support all lessons

## 6.1.0

### Enhancements ➕

- allow to configure postgres parameters using `.env`.
- use strict mode in mypy.
- when selecting a queue for user queue / override queue - show the user's queues first.
- reduce notification objects fetches bandwidth
- optimize `update_schedule` task
- show current user first in mentor list when editing a student's mentor
- show mentees first in "Create Chat" modal
- Added a button in class view to unassign all the student's override queues in that specific room or group
- add segel's brief for module and subject (like for exercise)

### Fixes 🩹

- limit docker log size.
- remove unneeded `rest_framework_simplejwt` stubs.
- set password for users created by CourseUserFactory, broken in #2012.
- remove unneeded `pgtrigger` stubs.
- remove unused `pyroscope` stubs.
- change all remaining `CharField`s from `null=True` to `default="", blank=True`:
  - `Assignment.description`
  - `Status.payload`
  - `CourseObject.sync_message` (`Program`, `Subject`, `Module`, `Exercise`)
  - `Exercise.style`
  - `HelpResponse.contents`
  - `Class.description`
  - `Notification.response_type`
  - `Queue.description`
  - `Lesson.description`
  - `Event.location`
- don't change text layout when navigating exercise matrix.
- remove unneeded `icalevents` stubs.
- create missing tags when loading exercises.
- many notification fixes:
  - don't receive browser notifications for old submissions or helps after resolving one (and other cases).
  - don't receive duplicate browser notifications when multiple tabs are open.
  - don't receive old browser notifications at rare "random" times.
  - receive a browser notification even when you have 0 unread "hive" notifications and then receive one (before you needed to have at least an existing 1).
- also load child rules when loading lessons from disk.
- don't reset work hours in matrix cell after 24 hours pass
- when exapnding a queue, fix order of nested items broken by #2029 queue deletion

## 6.0.1

### Enhancements ➕

- `manage_hive.py`'s `exec()` now prints the error before `exit()`ing
- use `django`'s error logger to show view exceptions in console

### Fixes 🩹

- `postgres/update.sh` doesn't fail anymore if `grafanareader` already exists
- docker build doesn't fail anymore (because of folder permissions) when `.tanstack` is already created
- Fix a bug where deleting a queue item didn't fix the order of the rest of the queue.
- Change `exercise.autocheck_tag` from `null=True` to `default="", blank=True`.

## 6.0.0

### Breaking 🔨

- Upgraded dependencies
- Rename `courseuser._valid` to `courseuser.valid`

### Enhancements ➕

- Support opening a notification in a new tab with middle click (like ctrl-click)
- Add typing annotation to tests

### Fixes 🩹

- Change some assertion errors to more indicative exceptions
- Rename some private fields to public
- Ignore UP046 and UP047 rules in ruff
- Fix pgadmin not working when hostname isn't hive.org
- Only check for program directory existing when editing, not when creating
- Make `manage_hive.py` work from any cwd
- Make `manage_hive.py` check errors also for commands that don't print output
- Fix getting more than one help notification for a hanich it they are seated more than once in a class
- Fix assignment notifications in mentor view not being filtered to mentees

## 5.12.0

### Enhancements ➕

- In queue/subject matrixes - change "hide empty" to be on by default
- Add a button in notifications to see all notifications instead of only unread
- Use ruff instead of black, isort, flake8 for linting
- Improve display of checker name in override

### Fixes 🩹

- Hanich can't bypass the view and query his already read notifications from the backend
- Make checker.py not executable
- Also bump version in `api/core.yaml`
- Center waiting spinner correctly
- Import settings correctly from django

## 5.11.1

### Fixes 🩹

- Fix places where dynamic title was missing
- Improve display of disable class/user queue buttons
- Bump version in `uv.lock` as well

## 5.11.0

### Breaking 🔨

- Ignore global filters in Mentor pages (Classes, Students, Mentees, Programs)
- Override queue can continue into class queue and user queue, if they're not disabled for the user.
- Change existing `core` hooks in `.pre-commit-config.yaml` to run inside of docker

### Enhancements ➕

- Improve performance of exercises query
- Better separate "Create new module" and "Create new Exercise / Lecture" buttons
- Make the "Create Subject" button always visible without needing to scroll or search
- Speed up `docker compose up` by specifying a short interval
- Dynamic title behavior for each tab, Describing current page
- Improved performance of expanding queues, by keeping nested queues collapsed and only querying queue items when a queue is expanded.
- Add `restart: always` to `cadvisor`, `flower`, `rediscommander` containers
- Added utils for writing and reading json to and from the FS
- Manage Hive's version in the repo, using `bump-my-version`
- Add a release guide
- Various frontend performence improvements (avoid re-renders)
- Add an App Info button for segel, displaying Hive's version
- Add `wdyr` to development environment, configurable via `HIVE_RUN_WITH_WDYR`
- Set python version to 3.12 in pyproject.toml
- Run tsc faster in pre-commit
- Add GLBOAL_FS_LOCATION setting to which global data is saved (tags.json, event_colors.json), to allow easy override in tests

### Fixes 🩹

- Remove extra padding in ObjectSelect
- Fix a bug with moving user queues inside other queues
- Fix a bug where "Monitor" would open grafana in a new tab only once (clicking on it multiple times led to the same tab)
- The subject and mentor nav bars aren't moved left a little by the scrollbar anymore
- Fix getting more than one submission notification for a hanich it they are seated more than once in a class
- Fix the help list page sometimes resetting to 0
- Fix alignment of open/resolve buttons and checkboxes in help/chat forms
- Fix the current docs list item not being highlighted
- Fix cases where tags weren't saved correctly to FS on exercises, when tags were removed/renamed/deleted

## v5.10.1

### Fixes 🩹

- Fixed a bug preventing adding items to queues

## v5.10

### Breaking 🔨

- Docker image names have been standardized to `hive/<service>` and `hive/<service>-base`.

### Enhancements ➕

- Lectures are now sorted alongside exercises of the same order.
- Added a "Go to Specific Date" button in schedule.
- Allow segel to set students help responses to resolved && assignment responses to segel only (hide from students).
- Added a "Segel Brief" field to exercises.
- Performance Improvements for Object Selection (e.g. selecting exercise to add to queue)
- Reduced module page load time by not expanding the queue and helps by default.

### Fixes 🩹

- Changing a user's program won't clear their classes.
- Expanding a nested queue will correctly add its subqueues.
- Text attachments now use utf8 encoding to show hebrew correctly.
- Autochecks now take only the `output.json` and not the whole `/mnt/autocheck` folder.
- Fixed a bunch of edge cases where updating or deleting lessons, queues or modules did not trigger FS save correctly or update student assignments.
- Fixed a bug where changing queue item's nested queue to exercise could create ghost items in queue matrix.
- Fixed an offline build bug

## v5.9

Breaking:

- Hive's core server's dependencies are now managed using `uv`.
- Kiosk schedule view is now accessible through Teacher users instead of staff with a few UX fixes.
- Hive now moves deleted subjects, modules, and exercies to a trash folder instead of deleting the files. The new trash folder mount needs to be configured using `HIVE_TRASH_PATH`.

The Rest:

- fixed a bug where queue description was required by loaded queues.
- fixed a bug where duplicate queue was failing.
- fixed a bug where dialogs could not be scrolled.
- added health check for database and core containers, removed `sleep(5)` from `manage_hive.py init`.
- added support for windows containers in autochecks.
- fixed a bug preventing assignment response fields from having a value of 0.
- fixed a bug that frontend did not receive certain envs in prod mode.
- added clear indicator to teach users.

## v5.8.4

Breaking:

- queue item order in `queues.json` is now ignored, items are read and written based on position.

The Rest:

- queue item ordering is now handled in the DB, fixing a race condition the could cause a student to receive a choice of two assignments by causing two items to have the same order. **make sure to run `manage_hive.py update` after updating to to handle any duplicate orders in the DB and protect from future ones**
- student groups are loaded for all programs before program content, fixing a bug where fields were not loaded for student groups.
- updated dummy course.
- Drawer, navbar, and WIP button improved to better handle small screens.
- fixed a bug where dialogs were not closing correctly.
- Removed redundant scroll bars from the help page.

## v5.8.3

Breaking:

- Exercise matrixes are now filterable and orderable.

The Rest:

- Fixed a bug where editing an assignment response would convert it to a comment.
- Fixed a bug where auto-toilet would not create histories.
- Dear student default is configurable (`HIVE_DEAR_STUDENT_DEFAULT`).
- "Daily Review" exercise name now contains the date.

## v5.8.2

Breaking:

- Fixed a bug (or bad feature) causing lectures to assign queues
- Fixed a bug where lesson rules without a class did nothing instead of applying to all students
- To allow default queues, Daily Review queue has been renamed from "Daily Review" to "Queue". This will be done automatically by a migration, so **make sure to run `manage_hive.py update` after updating.**
- Autoseat (move students to seat based on hostname) now runs manually by clicking a button in the class page. This feature must still be enabled in the program settings, or the button won't appear.
- Permission fixes - students can no longer view field groups, checkers can now view student groups.
- In markdown presentations, disabled reveal auto-scaling which messed up graphics.
- Global program filter now only applies to subject bar.

The Rest:

- Checkers can now view queue matrixes.
- When staff view daily review responses, fields are now correctly filtered per student. Fields can also be filtered in the field edit view.
- When mentoring a specific assignment and closing exercise/solution preview, returns to the assignment.
- Daily review creation now ignores events for the `HIVE_DAILY_REVIEW_SUBJECT_NAME` subject.
- Disable proxy_buffering for files used by the autozip feature.
- Log error instead of raising an exception on hive api timeout.
- Fixed a bug preventing from editing new checkers.
- Autocheck timeout can be configured in `HIVE_AUTOCHECK_CONTAINER_TIMEOUT_SECS` (defaults to 600).
- Pressing escape will now exit dialogs.
- Tightened race condition prevention in current assignment calculation.
- Matrixes now indicate if a user is allowed to choose between exercises.
- Auto complete fields handle empty values better.
- Dear student off by default. Added fix for non-binary, and made gender field available to self.
- "Alert staff member" Button icon changed (to distinct it from "Notify Students" button), and it now adds comments to assignments instead of notifications.
- When editing lesson rules, no longer default to last rule to prevent mistakes
- Renaming modules will rename the default lesson, and creating modules will raise sensible error if a lesson already exists with the same name.
- Default queues will be created for new modules, with a matching lesson rule.
- Dragging text in seating chart dialogs no longer drags the seat.
- Subject bar is now searchable.
- All autocomplete fields now support fuzzy search.
- Registration secret is now a password field.
- Fixed bug in assignment response forms where numeric field limits were not displayed correctly if the limit was 0.
- Added module and exercise name to assignment sticky header.
- Added module drawer support for collapse for staff.
- Allow scroll in seating map when tab is small.
- More info in student pictures.
- Fixed a color issue in matrix and queues exercise titles.
- Fixed a bug related to matrix filter by mentor.
- Fixed a filtering issue that might have caused slow loading times for checkers when viewing matrixes.
- Matrixes now support filtering by user.
- Matrixes can now be ordered randomly, or by check waiting time.
- Exercise folders are now only created based on config (e.g. markdown folder is only created if preview is markdown).
- Added option for multiple response questions.
- Stopped resetting student assignment responses on response (this was added so they don't submit multiple times, but since v5.8 the form indicates success clearly and scrolls to the new response, so this was only a limitation on long forms).
- Assignments can now be flagged, and flagged assignments will be highlighted in the matrix.
- Fields can now be duplicated.
- Add link utilizing the student host under the host button.
- Updated expired dummy certificates.

## v5.8.1

Breaking:

- Environment variables containing `\$` will now be replaced with `$` allowing to escape a `$`

The Rest:

- Fixed a bug preventing daily review from working
- Fixed levels to studentgroup migration (rename "Studentgroup" to "Student Group").
- Fixed a bug preventing from HIVE_API_URL from being called on new assignments.
- Fixed a title direction issue in presentations.
- Fixed a bug preventing adding student class by editing the student.
- Fixed named seats being deleted when removing students from classes using class or student edit.
- Fixed a bug preventing deleting modules with queues with items.
- Fixed a bug causing autochecks not to work due to response not containing user.
- Fixed a bug where a UserHistory object was not created when an exercise was chosen.
- An empty Metrics folder is now part of the repo to help prometheus.
- Fixed a bug causing error snackbar not to appear when editing assignment responses.
- Form fields can now be filtered for groups
- Daily Review creates one exercise and uses form field group filter for filtering event attendees
- Check in script was changed, it uses libraries and windows apis.
- Fixed a bug preventing creation of user queues
- Fixed a bug causing exercises to appear in wrong order in matrixes

## v5.8

**IMPORTANT: This version contains a major refactor of queue logic & schedule logic. This update should make Hive faster and more reliable - please report any issues you might experience!**

Breaking:

- Any queue can now be nested in another queue, as long as loop (A in B, B in C, C in A) are not created.
- **Queues now only live under modules and users**. When upgrading, hive will create a new subject called "Hive. Upgrade {random}" with a module called "Hive Upgrade - 00 - Program" under which all program queues will be moved, and a module named "Hive Upgrade - {n} - {Subject Symbol}. {Subject Name}" for each subject. A queue's module can be changed, so you can move them from there to wherever you see fit! **If you are not upgrading from a running instance of hive, the subject and program queue files will be ignored**, not loaded, and the upgrade script does not fix this. Either fix them manually (not recommended) or run Hive5.7.1 and upgrade to Hive5.8 using `./manage_hive.py --env prod update`
- A "Daily Review" feature was added, accessible from the schedule page. Multiple new .env parameters were added to support it.
- **Schedule uses the same format, with the exception that module names are now treated as lesson names.** The migrations automatically create a lesson for each module that should be equivalent to the previous logic in terms of the queue it assigns, and with the same name as the module, so no changes should be required of users.
- The schedule updates the current course event if a student is moved to or in the class, or if it changes. **Note that to "override" the schedule, you must either remove the class from the event, or disable auto schedule for the program.**
- As part of queue performance improvements, assignment status and queue rule are now stored as a number in the DB. The API is unchanged, but this might affect dashboards.
- The QueueOwner table was removed, but this might affect dashboards.
- Levels were renamed to Student Groups. **The file levels.json under each program should be renamed student_groups.json**
- Comment responses now use staff fields for staff and student fields for students. Before, specificaly for comment, a field appeared only if it was for both.
- The "Override" toggle was replaced with a separate Override queue. When this queue is set, the class and user queue are ignored.
- Default check in port at `HIVE_CHECK_IN_URL` is now 15176
- Only staff can see picture avatars of students (for checkers and other students they are hidden)
- When responding with the stuff-only box checked, status will be updated but old status will still be displayed to the student

The Rest:

- Added a "copy path" for subjects/modules/exercises, the base path accessible to staff should be configured at `HIVE_STAFF_FS`.
- Added support for PATBAS preview, relevant envs are `HIVE_EXERCISE_PATBAS_PREVIEW_PATH`, `HIVE_EXERCISE_PATBAS_MD_FOLDER_PATH`,`HIVE_EXERCISE_PATBAS_MD_FILE_PATH`
- Students can move automatically between rooms based on hostname, this can be enabled by admins in the Program page.
- Added a new queue mode - "choose" - which allows students to choose between multiple exercises.
- Fixed a potential bug where queue signals don't trigger on assignment deletion.
- Enable checkers to login using the hive password if `HIVE_LDAP_AUTHENTICATION` and `HIVE_ENABLE_REGISTRATION` is enabled
- Changed student's 'New Exercise' popup to 'Current Exercise'
- Added a download button in PDF previews
- Add hostname field to students & check_in script
- Clearly mark when a student is in "override mode" in the matrix view
- Scrolling up when submitting exercise
- Add option for Enable/Disable exercises in queues
- Improved matrix cell design
- Improved queue item design
- Chats visibility can now be set to "All Staff", "All Staff And Checkers" and "Author Only"
- Students now see exercises in the order they opened for them
- Improved mentor pages
- Added duplicate queue button
- Course objects can now be moved
- Improved dear student text
- Fixed minor menu & navigation bugs
- Moved check_in script here, fixing a bug along the way.
- When adding module to queue, you can filter which exercises to add by tags.
- Matrix cells can be faded out by status in the global filters for better readability.

## v5.7.1

Breaking:

- Fixed a bug allowing students to access lecture and exercise preview files as assets. The fix requires media to be under a folder named by the new `HIVE_EXERCISE_MD_MEDIA_PATH` env.

The Rest:

- Changed dear_student default in ChatResponse to be false.
- Fixed a bug preventing subject bar from loading for non-staff.
- Fixed multiple bugs causing deletes and creates of course items to fail.
- FS loading status is now visible to staff in UI.

## v5.7

**IMPORTANT: Postgres was updated. If updating from a previous version, some steps must be taken BEFORE the update - see bellow.**

Breaking:

- Fixed a bug where you could create multiple classes \ levels with the same name.
- Removed pyroscope
- Updated dependencies, including Postgres Version. **Before upgrade, run `docker compose exec database pg_dumpall > dump.sql`. Delete the db folder after backing it up separately (configured in $HIVE_DATABASE_PATH), only now upgrade hive - make sure to keep `dump.sql`. After the upgrade, run `docker compose cp dump.sql database:/dump.sql` to copy the file into the db, and then run `docker compose exec -i database psql -f /dump.sql` to load it.**
- HIVE_ENABLE_PASSWORD_CHANGE was renamed HIVE_ENABLE_PW_CHANGE

The Rest:

- In presentations, added dark and light mode, labels in chartjs, default css, support for columns, videos, images in svgs, fragments in inkscape, and math.
- Fixed a bug preventing clicking on the attachment upload button with the enter key.
- Added support for multiple responses for a single assignment autocheck run.
- Fixed a bug where you would couldn't delete a course object because of a reference to a help that's not available anymore.
- Fixed a bug where autocheck images without tag would cause "invalid reference format"
- Images are tagged in release
- Changes in Hive's GUI (Graphical User Interface) now instantaneously write to the filesystem (not the other way around).
- "Dear student" can be auto added, gender-aware, to staff responses.
- Fields and help responses can be autocompleted with top response!
- Added multiple choice fields
- Improved Matrix UI, adding sum & average work time
- Fixed a bug preventing creating the first subject in a program
- Allow adding items to queues anywhere, instead of only at the end
- Fixed a bug preventing CourseObject creation signals from succeeding in some cased, causing errors when saving to disk.

## v5.6

- Added student limit to auto-toilet
- Fixed a bug where unsupported attachments were opened instead of downloaded
- In queues and matrices, the text displayed in front of a subject will change color depending on whether the subject's color is bright or dark.
- Replaced the submission count with a total check count and manual check count in assignment matrixes (Manual is the number in the rounded bracket (Redo, Manual) while the total (Redo, Done, Autocheck) is the one outside the brackets), Note: submission count is still being counted and stored in the db.

## v5.5

**IMPORTANT: Before updating to this version, make sure that the path HIVE_COURSE_DIRS_PATH contains only program folders, that all program names are identical to their folder name (location), to update your env configuration and to run the update script from the scripts repo**

Breaking:

- Added support for lectures and MD previews. _If loading a course from a previous year, check out the scripts repo for an upgrade script._
- As part of this change, the FS configurations were changed, adding support for lectures and allowing metadata to be stored in a different path than child items. The default values were also changed to support lectures. _Make sure to update these parameters to match your folder structure!_
- The HIVE_FRONTEND_LOGO env was renamed to HIVE_FRONTEND_STATIC.
- Fields only appear on comment responses if they are on both segel and hanich responses.
- _Fields are now saved differently in the database. If loading an old course from disk, check out the scripts repo for an upgrade script._
- Calendar is now sorted by location, and not by invitees
- To support cross-program queues, all programs are now auto-loaded together on first run initialization, meaning all folders in HIVE_COURSE_DIRS_PATH will be treated as programs in newly created instances of Hive.
- _In turn, program names are now used as their FS location_

The Rest:

- Added some documentation!
- Queues can contain items from other programs
- Alerts now persist on helps and assignments, students currently working on an assignment can be notified, and toilet permission sends a notification
- Checkers can now be allowed access to chats, and a bulk respond option was added for helps
- Module queue duplication - module queues can be added expanded into other module queues
- Classes duplication - classes can be added expanded into other classes
- Downloads for images and PDF attachments will now open a preview
- Levels can be made student-visible and used as attendees in events
- Autochecks have tags, more fields, better logs, and can be re-run manually
- Fixed a bug causing some exercises added to queues not to appear in the matrix or be assigned to students
- Fixed a bug preventing queues referencing other modules or subjects from being loaded
- Fixed a bug preventing students from canceling toilet request
- TS Improvements
- Frontend project structure improvements
- Minor bug fixes & Improvements

## v5.4

Breaking:

- Next.js replaced with vite and tanstack router, significantly speeding up development environment
- All envs start with hive
- Pyroscope disabled by default to improve performance
- Multiple config changes to improve performance

The Rest:

- Student history is now recorded. Currently no UI for this is implemented - this data will be accessible as dashboards in grafana.
- Filtersets are now managed by clearance levels.

## v5.3.1

Minor bugfixes & features

Breaking:

- Full day events are no longer supported
- Raise hand can be disabled per program, and is disabled by default
- Subject names must be unique across programs for calendar parsing. Migrations will fail if subjects have the same name. _Note that subjects can still have the same symbol._
- Remove the service permission. All service users will become Staff.

The Rest:

- Calendar UI improvements, including kiosk controls on top-left corner (visible on mouse hover)
- Add "room" status
- Students cannot see module name in calendar
- Move grafana data to volume to fix permission error
- In forms, number field alignment is now based on title

## v5.3

This version merges the autochecks and schedule backend into core, as well as multiple frontend changes.

Breaking:

- All previous event color data and autochecks logs will still exist in the DB, but Hive will ignore them.
- New kiosk & single-day schedule UI. Events MUST belong to a class or they will not appear in schedule. Location may be added to events.
- Schedule is now based on class only. The schedule file is called "Calendar.ics", and will be accessible to all programs. Also, when "auto schedule" is enabled, this will apply to all classes in the program (so a student in program A, belonging to a class in program B, if only program B has auto-schedule, will still have auto-schedule)

The Rest:

- Management page was split up - tags are editable from the tag selection menu on exercises, event colors from the schedule screen, and everything else from the mentor tab
- Added full screen class view, auto refresh and improved UI of calendar page
- Added nice frontend links to all the monitoring services
- Some more minor bugfixes

## v5.2.1

Fixes a bug causing on assignment creation services to block and slow assignment creation.

## v5.2.0

This release contains significant performance improvements and adds multiple profiling and management endpoints.

- /grafana - performance dashboard. _Note: this endpoint is accessible to staff users as well as admins, in preparation for student metrics dashboards_
- /prometheus - django endpoint performance
- /pyroscope - django profiling
- /cadvisor - docker profiling
- /flower - celery profiling & management
- /pgadmin - db management (postgres stats are also enabled with this release)
- /rediscommander - cache management

## v5.1.3

- fixed a bug that ordered items from nested, long queues incorrectly.

## v5.1.2

- even better current assignment calculation, fixing another edge case where restarting hive could lock forever
- added management scripts
- removed hanich fields for staff users
- better font for responses
- removed kubernetes
- added playwright for simulating load
- **breaking in dev:** default host is now "hive", and default API_URL is now "" for better dev scripts

## v5.1.1

- fixed schedule permission errors
- fixed critical performance & race bug in current assignment calculation
- limited number of celery workers

## v5.1.0

Breaking:

- Differentiate between כיתה (class) and הקבצה (level). **Note that queues can only be assigned to הקבצה from now on - if you are migrating a n existing DB, please reach out in the WhatsApp group for help with this**
- Improved notifications - **note that notifications now require ssl to use valid certificates**

The Rest:

- Re-implemented queue calculation to improve performance and fix related bugs
- Programs are no longer a security feature, allowing assigning users exercises from different programs & creating mixed classes
- Support auto-zipping exercise & patbas
- Allow users to change their passwords, support checker registration using a secret key
- Improved matrix UI, including overdue assignments & staff reminders, and sort by advancment
- Providing base images as assets - you no longer need a dev environment online, nor docker hub offline
- Fixed some staff responses showing to students and some other staff responses not showing to checkers
- Made subject loading async
- Multiple UI bugfixes and improvements
- Changed frontend to use Next14, app dir and orval

## v5.1.0-beta2

Minor fixes & improvements

## v5.1.0-beta

Beta release of 5.1.0 which includes a refactor of queue code to use recursive queries and removal of programs as a security feature along with many minor improvements.

## v5.0.2

Adds default classes

## v5.0.1

The latest stable release of Hive, for courses starting until December 23.

For courses starting January 24 and later, it is recommended to download the main branch (which contains improved performance and cool new features as part of the upcoming v5.1.0) - just make sure to download the production-ready tag before your course starts!

## v5.0

The first-ever stable release of Hive5!

## v4.1

Last known version of main for Hive 4.

**Warning**: Hive4's main branch was notoriously unstable. Use with caution, and proceed at your own risk.
