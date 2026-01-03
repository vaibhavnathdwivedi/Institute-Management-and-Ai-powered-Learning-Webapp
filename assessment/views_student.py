from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status
from datetime import date

from assessment.models import AssessmentStore, AssessmentSubmission
from schools.models import AccountAffiliation, ClassAssessment


@api_view(["GET"])
def get_assessments_student(request):
    """
    Return assessments for the logged-in student.
    Supports filtering by competition category.

    Query param:
        competition_type=SCHOOL
            -> only class/school assessments
        competition_type=COMPETITION
            -> only competition prep assessments
        (omit)
            -> return both buckets as { "school_assessments": [...], "competition_assessments": [...] }
    """
    # 1. auth
    if request.user.is_anonymous:
        return Response(
            {"error": "Authentication required."},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    # 2. must be a student
    if request.user.role != "student":
        return Response(
            {"error": "Only students can access this endpoint."},
            status=status.HTTP_403_FORBIDDEN,
        )

    # 3. find student's school
    try:
        school = AccountAffiliation.objects.get(account=request.user).school
    except AccountAffiliation.DoesNotExist:
        return Response(
            {"error": "Student is not affiliated with any school."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 4. find student's class mapping (standard + section)
    try:
        class_assessment = ClassAssessment.objects.get(
            school=school,
            account=request.user,
            role="student",
        )
        standard = class_assessment.standard
        section = class_assessment.section
    except ClassAssessment.DoesNotExist:
        return Response(
            {"error": "Student is not assigned to any class."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    # 5. base queryset: all assessments for this class
    base_qs = AssessmentStore.objects.filter(
        school=school,
        standard=standard,
        section=section,
    )

    # 5.1 Add sorting logic
    sort_by = request.GET.get("sort_by")

    if sort_by == "recent":
        base_qs = base_qs.order_by("-created_at")  # Newest first
    elif sort_by == "due_soon":
        base_qs = base_qs.order_by("due_date")  # Closest deadline first
    else:
        base_qs = base_qs.order_by("-created_at")  # Default: newest first

    # 6. student submissions so we can attach score/status
    submitted_qs = AssessmentSubmission.objects.filter(
        student=request.user,
        assessment__in=base_qs,
    ).select_related("assessment")

    # for O(1) lookup by assessment id
    submissions_by_assessment_id = {
        s.assessment_id: s for s in submitted_qs
    }

    def serialize_assessment(assessment):
        sub = submissions_by_assessment_id.get(assessment.id)
        base_payload = {
            "id": assessment.id,
            "name": assessment.assessment_name,
            "assessment_name": assessment.assessment_name,
            "assessment": assessment.assessment,
            "assessment_description": assessment.assessment_description,
            "description": assessment.assessment_description,
            "standard": assessment.standard,
            "section": assessment.section,
            "due_date": assessment.due_date,
            "duration": assessment.duration,
            "teacher": assessment.teacher.username,
            "competition": assessment.competition,
        }

        if sub:
            return {
                **base_payload,
                "status": "submitted",
                "max_score": sub.max_score,
                "obtained_score": sub.obtained_score,
                "remark": sub.remark,
                "submitted_at": sub.submission_date,
            }
        else:
            status_val = "missed" if assessment.due_date < date.today() else "pending"
            return {
                **base_payload,
                "status": status_val,
                "max_score": None,
                "obtained_score": None,
                "remark": None,
                "submitted_at": None,
            }

    # 7. check filter mode
    mode = request.GET.get("competition_type")

    if mode == "SCHOOL":
        # only normal school/class assessments
        filtered = base_qs.filter(competition="SCHOOL")
        result = [serialize_assessment(a) for a in filtered]
        return Response(result, status=status.HTTP_200_OK)

    if mode == "COMPETITION":
        # anything that's not SCHOOL = competition prep
        filtered = base_qs.exclude(competition="SCHOOL")
        result = [serialize_assessment(a) for a in filtered]
        return Response(result, status=status.HTTP_200_OK)

    # 8. default: return BOTH buckets in a structured way
    school_items = [serialize_assessment(a) for a in base_qs.filter(competition="SCHOOL")]
    competition_items = [serialize_assessment(a) for a in base_qs.exclude(competition="SCHOOL")]

    return Response(
        {
            "school_assessments": school_items,
            "competition_assessments": competition_items,
        },
        status=status.HTTP_200_OK,
    )
