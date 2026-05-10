export function open_close_sidebar(){
    console.log("open_close_sidebar() called");
    const app_container = document.querySelector(".app-view:not(.hidden) .app-container");
    if (!app_container) return;
    app_container.setAttribute('data-sidebar-state',
        app_container.getAttribute('data-sidebar-state') === 'open' ? 'closed' : 'open');
}
