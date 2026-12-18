# CourseCompass - SRS v2.0

## FR-21: Favorite Courses

The system shall allow students to view, add
and remove courses from their personal favorites.

### UC-21: Manage Favorite Courses

Related FR: FR-21

Actor: Student

Preconditions:
- The student is authenticated.
- The student profile is available.
- The favorites repository is available.

Main Flow:
1. The student opens Favorite Courses.
2. The system displays the student's favorites.
3. The student enters a course code.
4. The system validates the course.
5. The system adds the course to the favorites.
6. The system displays the updated list.
7. The student may remove a saved course.

Alternative / Exception Flows:
- A1: Invalid course code: reject the request.
- A2: Duplicate course: display an error.
- A3: Unavailable course: display an error.
- A4: Unauthorized user: deny access.
- A5: Repository unavailable: display an error.

Postconditions:
The student's favorite course list is updated
when the repository operation succeeds.

Implementation Note:
Database persistence requires team integration.


## FR-22: Compare Course Sections

The system shall allow students to compare two
different sections of the same course.

### UC-22: Compare Course Sections

Related FR: FR-22

Actor: Student

Preconditions:
- The student is authenticated.
- The course is active.
- Section information is available.

Main Flow:
1. The student opens the course details.
2. The student selects Compare Sections.
3. The system displays the available sections.
4. The student selects two different sections.
5. The system validates the selection.
6. The system displays the sections side by side.
7. The student reviews instructors, rooms,
   schedules, capacity and available seats.

Alternative / Exception Flows:
- A1: Missing selection: request two sections.
- A2: Same section: display a validation error.
- A3: Invalid section: reject the selection.
- A4: Course not found: display an error.
- A5: Section data unavailable: display an error.

Postconditions:
The comparison is displayed without modifying
the student's registration or timetable.