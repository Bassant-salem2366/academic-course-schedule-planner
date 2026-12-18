def group_sections(rows):

    sections = {}

    for row in rows:

        number = row.sectionNo

        if number not in sections:

            sections[number] = {
                "section_no": number,
                "instructor": row.instructor,
                "room": row.room,
                "capacity": row.capacity,
                "available_seats": row.availableSeats,
                "schedule": []
            }

        if row.dayOfWeek and row.startTime and row.endTime:

            slot = {
                "day": row.dayOfWeek,
                "start": row.startTime.strftime("%H:%M"),
                "end": row.endTime.strftime("%H:%M")
            }

            if slot not in sections[number]["schedule"]:

                sections[number]["schedule"].append(slot)

    return list(sections.values())


def compare_sections(sections, first, second):

    if first is None or second is None:

        return None, "Select two sections."

    if first == second:

        return None, "Select two different sections."

    first_section = None
    second_section = None

    for section in sections:

        if section["section_no"] == first:

            first_section = section

        if section["section_no"] == second:

            second_section = section

    if first_section is None or second_section is None:

        return None, "Invalid section selection."

    return [first_section, second_section], None