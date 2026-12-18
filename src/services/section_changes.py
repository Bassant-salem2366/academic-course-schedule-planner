def get_section_changes(section, old_slots, instructor, room, new_slots):

    changes = {}

    if section.instructor != instructor:

        changes["instructor"] = {
            "old": section.instructor,
            "new": instructor
        }

    if section.room != room:

        changes["room"] = {
            "old": section.room,
            "new": room
        }

    old_schedule = []

    for slot in old_slots:

        old_schedule.append((
            slot.dayOfWeek,
            slot.startTime.strftime("%H:%M"),
            slot.endTime.strftime("%H:%M")
        ))

    if sorted(old_schedule) != sorted(new_slots):

        changes["schedule"] = {
            "old": old_schedule,
            "new": new_slots
        }

    return changes