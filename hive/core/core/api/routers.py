from rest_framework.routers import APIRootView, DefaultRouter


def create_router(name: str, description: str) -> DefaultRouter:
    """
    Helper function to create routers, so their name looks nice in DRF's browsable API .

    Args:
        name (str): The router's title
        description (str): The router's description

    Returns:
        DefaultRouter: A router with these parameters.
    """
    view: type[APIRootView] = type(name, (APIRootView,), {})
    view.__doc__ = description
    router: type[DefaultRouter] = type(name + "Router", (DefaultRouter,), {})
    router.APIRootView = view
    router.root_view_name = name.lower()
    return router()
