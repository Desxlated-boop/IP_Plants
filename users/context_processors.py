def user_roles(request):
    return {
        "is_watering_manager": request.user.is_authenticated
        and request.user.has_perm("waterings.cancel_any_watering")
    }
