#!/usr/bin/env bash
# Phase 15b.1: local release inventory; never stages, commits or pushes.
set -uo pipefail
export GIT_PAGER=cat PAGER=cat
PUSHOVER_REPO="${PUSHOVER_REPO:-$HOME/bin/all/pushover}"
FRAME_REPO="${FRAME_REPO:-$HOME/bin/all/picture-frame}"
HOLIDAY_REPO="${HOLIDAY_REPO:-$HOME/bin/pi/holiday_display}"
failed=0
review_repo() {
    local repo="$1" file count=0
    shift
    printf '\n\033[7m RELEASE INVENTORY: %s \033[0m\n' "$repo"
    if ! cd -- "$repo" || ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
        printf 'FAIL: Not a Git working tree\n'
        failed=1
        return
    fi
    if [[ "$(git rev-parse --show-prefix)" != '' ]]; then
        printf 'FAIL: Expected repository root\n'
        failed=1
        return
    fi
    for file in "$@"; do
        if [[ ! -f "$file" || -L "$file" ]]; then
            printf 'MISSING OR UNSAFE: %s\n' "$file"
            failed=1
        elif git ls-files --error-unmatch -- "$file" >/dev/null 2>&1; then
            printf 'TRACKED: %s\n' "$file"
        elif git check-ignore -q -- "$file"; then
            printf 'IGNORED (review before staging): %s\n' "$file"
            failed=1
        else
            printf 'UNTRACKED: %s\n' "$file"
        fi
        count=$((count+1))
    done
    printf 'Expected paths checked: %s\n' "$count"
    printf '\n\033[7m Working tree status (review all paths) \033[0m\n'
    git status --short --untracked-files=all || failed=1
    printf '\n\033[7m Existing tags \033[0m\n'
    git tag --list --sort=-version:refname || failed=1
    printf '\n\033[7m Whitespace checks \033[0m\n'
    git diff --check || failed=1
    git diff --cached --check || failed=1
}

review_repo "$PUSHOVER_REPO" \
    documentation/PUSHOVER-INTEGRATION-14g.md \
    documentation/REGRESSION-15a.14.md \
    documentation/REGRESSION-15a.4.md \
    verify-projects-phase15a.14.bash

review_repo "$FRAME_REPO" \
    .gitleaksignore \
    README.md \
    documentation/PUSHOVER-INTEGRATION-14b.md \
    documentation/PUSHOVER-INTEGRATION-14c.md \
    documentation/SECURITY-15a.10.md \
    documentation/SECURITY-15a.11.md \
    documentation/SECURITY-15a.12.md \
    documentation/SECURITY-15a.12a.md \
    documentation/SECURITY-15a.13.md \
    documentation/SECURITY-15a.6.md \
    documentation/SECURITY-15a.7.md \
    documentation/SECURITY-15a.8.md \
    documentation/SECURITY-15a.9.md \
    openweather/client.py \
    picture-frame.py \
    pictureframe/application_lifecycle.py \
    pictureframe/log_paths.py \
    pictureframe/push_notifications.py \
    pictureframe/web_server.py \
    picturesDB5.py \
    tests/test_application_lifecycle.py \
    tests/test_database_branches.py \
    tests/test_database_queries.py \
    tests/test_database_utilities.py \
    tests/test_display_methods.py \
    tests/test_display_remaining.py \
    tests/test_display_startup.py \
    tests/test_display_weather_poll.py \
    tests/test_display_workers.py \
    tests/test_frame_remaining.py \
    tests/test_log_paths.py \
    tests/test_picture_messaging.py \
    tests/test_push_notifications.py \
    tests/test_pushover_integration.py \
    tests/test_unbuflogger.py \
    tests/test_weather_service.py \
    tests/test_web_server.py \
    unbuflogger/logger.py

review_repo "$HOLIDAY_REPO" \
    .gitleaksignore \
    README.md \
    documentation/PUSHOVER-INTEGRATION-14e.md \
    documentation/PUSHOVER-INTEGRATION-14f.md \
    documentation/SECURITY-15a.1.md \
    documentation/SECURITY-15a.12.md \
    documentation/SECURITY-15a.13.md \
    documentation/SECURITY-15a.2.md \
    documentation/SECURITY-15a.3.md \
    global_vars/gvars.py \
    holiday_display.py \
    push_notifications.py \
    seasonal_scheduler.py \
    tests/controller_fixtures.py \
    tests/test_color_setters.py \
    tests/test_color_sync.py \
    tests/test_controller_dialog_queries.py \
    tests/test_controller_drawing_dispatch.py \
    tests/test_controller_editing_controls.py \
    tests/test_controller_element_creation.py \
    tests/test_controller_element_sync.py \
    tests/test_controller_file_menu.py \
    tests/test_controller_font_menu.py \
    tests/test_controller_image_video_menu.py \
    tests/test_controller_media_import.py \
    tests/test_controller_palette_list.py \
    tests/test_controller_playback_modes.py \
    tests/test_controller_playlist_file.py \
    tests/test_controller_playlist_operations.py \
    tests/test_controller_shape_tools.py \
    tests/test_controller_text_dialog.py \
    tests/test_controller_transition_menu.py \
    tests/test_controller_video_settings.py \
    tests/test_display_controller_decorator_navigation.py \
    tests/test_display_controller_file_selection.py \
    tests/test_display_controller_settings.py \
    tests/test_display_playback_navigation.py \
    tests/test_display_poll_undo.py \
    tests/test_font_preview.py \
    tests/test_holiday_entrypoint.py \
    tests/test_push_notifications.py \
    tests/test_pushover_integration.py \
    tests/test_seasonal_scheduler.py \
    transition/autumn_leaves.py \
    transition/falling_particles.py \
    transition/seasonal_particles.py \
    transition/snow.py

printf '\n\033[7m RELEASE INVENTORY RESULT \033[0m\n'
if (( failed )); then
    printf 'REVIEW REQUIRED: Missing/ignored files or Git check failures.\n'
else
    printf 'PASS: Expected paths present and not hidden as untracked ignored files.\n'
fi
printf 'Review every changed path, security results and manual startup before committing.\n'
exit "$failed"
