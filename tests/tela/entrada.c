// Mouse and keyboard for a headless KWin (org_kde_kwin_fake_input; KWin needs KWIN_WAYLAND_NO_PERMISSION_CHECKS=1).
// Reads lines from stdin and answers "ok" to each:  m X Y | c BUTTON | p BUTTON (press) | r BUTTON (release) | k CODE[+CODE...] | s MS   (any number, in order)
// One process for the whole run, on purpose: when the last pointer leaves the seat while over a window, that window gets
// no leave event and stays hovered.
// Buttons are 272 left, 273 right, 274 middle; key codes are the kernel's (input-event-codes.h).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <wayland-client.h>
#include "fake-input.h"

static struct org_kde_kwin_fake_input *input;

static void add(void *data, struct wl_registry *registry, uint32_t name, const char *interface, uint32_t version)
{
    if (!strcmp(interface, "org_kde_kwin_fake_input") && version >= 4)
        input = wl_registry_bind(registry, name, &org_kde_kwin_fake_input_interface, 4);
}
static void del(void *data, struct wl_registry *registry, uint32_t name) {}
static const struct wl_registry_listener listener = {add, del};

#define WAIT(ms) (wl_display_roundtrip(display), usleep((ms) * 1000))

static int run(struct wl_display *display, char *line)
{
    for (char *op = strtok(line, " \n"); op; op = strtok(NULL, " \n")) {
        char *value = strtok(NULL, " \n");
        if (!value) return 1;
        if (*op == 'm') {
            char *y = strtok(NULL, " \n");
            if (!y) return 1;
            org_kde_kwin_fake_input_pointer_motion_absolute(input, wl_fixed_from_double(atof(value)), wl_fixed_from_double(atof(y)));
            WAIT(30);
        } else if (*op == 'c') {
            for (int down = 1; down >= 0; down--) { org_kde_kwin_fake_input_button(input, atoi(value), down); WAIT(60); }
        } else if (*op == 'p' || *op == 'r') {
            org_kde_kwin_fake_input_button(input, atoi(value), *op == 'p');
            WAIT(60);
        } else if (*op == 'k') {
            uint32_t keys[8];
            int n = 0;
            for (char *end = value; n < 8; value = end + 1) {
                keys[n++] = strtoul(value, &end, 10);
                if (*end != '+') break;
            }
            for (int j = 0; j < n; j++) { org_kde_kwin_fake_input_keyboard_key(input, keys[j], 1); WAIT(30); }
            for (int j = n; j--;) { org_kde_kwin_fake_input_keyboard_key(input, keys[j], 0); WAIT(30); }
        } else if (*op == 's') {
            WAIT(atoi(value));
        } else {
            return 1;
        }
    }
    return 0;
}

int main(void)
{
    struct wl_display *display = wl_display_connect(NULL);
    if (!display) return fputs("entrada: no Wayland display\n", stderr), 1;
    wl_registry_add_listener(wl_display_get_registry(display), &listener, NULL);
    wl_display_roundtrip(display);
    if (!input) return fputs("entrada: KWin offers no fake input\n", stderr), 1;
    org_kde_kwin_fake_input_authenticate(input, "flexoki-rams", "test");
    wl_display_roundtrip(display);
    char line[1024];
    while (fgets(line, sizeof line, stdin)) {
        puts(run(display, line) ? "bad" : "ok");
        fflush(stdout);
    }
    return 0;
}
