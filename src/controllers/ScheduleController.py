from models.ScheduleConflict import ScheduleConflict
def _to_minutes(time_value):
    """Convert 'HH:MM' strings or int minutes into integer minutes since midnight."""
    if isinstance(time_value,int):
        return time_value
    parts=str(time_value).strip().split(":")
    hours=int(parts[0])
    minutes=int(parts[1]) if len(parts)>1 else 0
    return hours*60+minutes
class ScheduleController:
    def __init__(self,policy=None):
        self.policy=policy
    def remove_course_from_draft(self,draft,section_id):
        removed=draft.remove_section(section_id)
        return{
            "removed":removed is not None,
            "removed_section":removed,
            "draft":draft,
            "total_credits":draft.total_credits(),
        }
    def detect_time_conflicts(self,sections):
        conflicts=[]
        count=len(sections)
        for i in range(count):
            for j in range(i+1,count):
                sec_a=sections[i]
                sec_b=sections[j]
                if sec_a.day!=sec_b.day:
                    continue
                start_a=_to_minutes(sec_a.start_time)
                end_a=_to_minutes(sec_a.end_time)
                start_b=_to_minutes(sec_b.start_time)
                end_b=_to_minutes(sec_b.end_time)
                overlap_start=max(start_a,start_b)
                overlap_end=min(end_a,end_b)
                if overlap_start<overlap_end:
                    conflicts.append(
                        ScheduleConflict(
                            section_a=sec_a,
                            section_b=sec_b,
                            day=sec_a.day,
                            overlap_start=overlap_start,
                            overlap_end=overlap_end,
                        )
                    )
        return conflicts
    def validate_credit_hours(self,draft,policy=None):
        active_policy=policy if policy is not None else self.policy
        total_credits=draft.total_credits()
        if active_policy is None:
            return{
                "valid":True,
                "total_credits":total_credits,
                "message":"No registration policy set",
            }
        is_valid,message=active_policy.validate_credits(total_credits)
        return{
            "valid":is_valid,
            "total_credits":total_credits,
            "message":message,
        }