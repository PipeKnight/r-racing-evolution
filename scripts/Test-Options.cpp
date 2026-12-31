// The runner's half of the settings, without a game: keys.ini written by the start window or RecompLauncher is read, completed and
// changed as the F1 menu does it. With a folder as argument the menu's pages are drawn into it as PPM pictures.
// Build in a patched backend: c++ -std=c++20 -Ihost -Iruntime/include $(pkg-config --cflags sdl2) Test-Options.cpp host/keymap.cpp host/quickmenu.cpp -lSDL2
#include "keymap.hpp"
#include "option_list.hpp"
#include "quickmenu.hpp"

#include <algorithm>
#include <cstdio>
#include <fstream>

namespace {
int failures = 0;

void check(bool good, const std::string &what) {
    if (!good) std::printf("FAIL %s\n", what.c_str()), ++failures;
}

keymap::Config read(const std::string &text, std::size_t expected_problems = 0) {
    keymap::Config config = keymap::defaults();
    std::vector<std::string> problems;
    keymap::parse(text, config, problems);
    check(problems.size() == expected_problems, "problems in: " + text.substr(0, 60) + (problems.empty() ? "" : " -> " + problems[0]));
    return config;
}

void save(const std::string &folder, const char *name, const quickmenu::Picture &p) {
    std::ofstream out(folder + "/" + name + ".ppm", std::ios::binary);
    out << "P6\n" << p.width << " " << p.height << "\n255\n";
    for (std::uint32_t c : p.rgba) out.put(char(c)).put(char(c >> 8)).put(char(c >> 16));
}
}  // namespace

int main(int argc, char **argv) {
    // the file the game writes itself: complete, no problems, nothing chosen but the look
    const std::string fresh = keymap::default_file_text();
    check(keymap::has_keys(fresh), "the default file has keys");
    check(read(fresh).saved.size() == 1, "the default file chooses only the look");

    int values = 0;
    for (const options::Option &o : options::kAll) {
        if (o.place == options::Place::keys) continue;
        check(keymap::option_index(o.key, o.normal) >= 0, std::string(o.key) + " has its normal value");
        for (int i = 0; i < o.count; ++i, ++values) {
            const std::string word = o.choices[i].word, line = std::string(o.key) + " = " + word;
            // a file with only settings, as a launcher makes it, gets the keys and keeps the setting
            check(!keymap::has_keys(line + "\n"), "no keys in " + line);
            const std::string full = keymap::complete_file_text(line + "\n");
            check(keymap::has_keys(full), "completed " + line);
            const keymap::Config config = read(full);
            check(keymap::option_word(config, o.key) == word, "read back " + line);
            const keymap::Config normal = keymap::defaults();
            check(std::equal(std::begin(config.inputs), std::end(config.inputs), std::begin(normal.inputs)), "the keys stay with " + line);
            // F1 changes the line in place
            const std::string changed = keymap::with_option(full, o.key, o.normal);
            check(keymap::option_word(read(changed), o.key) == o.normal, "changed back " + line);
            check(keymap::with_option(changed, o.key, word) == full, "nothing else changes with " + line);
        }
    }
    check(read("mix_headroom_db = 9\nscale = 6\nlook = soft\nsharp_2d = 2\n").headroom_db == 9, "headroom");
    check(read("scale = 6\n").scale == 6 && read("scale = low-spec\n").scale == 1 && read("scale = auto\n").scale == 2, "scale numbers");
    check(read("look = 3\n").look == 3 && read("sharp_2d = 2\n").sharp_2d == 2, "older numbers");
    read("scale = 5\nlook = 9\nvsync = maybe\nwindow_size = big\n", 4);
    check(keymap::option_word(read("window_size = 1000x700\n"), "window_size") == "1000x700", "own window size");

    // RecompLauncher joins keys with ", "; a launcher file with a button layout keeps it when it is completed
    const keymap::Config keys = read("cross = Space, Enter\npad_buttons = Circle, Cross, Square, Triangle, L1, R1, L3, R3\n");
    check(keys.inputs[keymap::Cross].size() == 2 && keys.pad.assignment[0] == 1, "keys and layout");
    const std::string layout = keymap::complete_file_text("pad_buttons = Circle, Cross, Square, Triangle, L1, R1, L3, R3\nvsync = on\n");
    check(read(layout).pad.assignment[0] == 1 && keymap::option_word(read(layout), "vsync") == "on", "completed layout");

    quickmenu::Values v;
    v.look = keymap::look_name(5), v.scale = keymap::option_label("scale", "1"), v.camera = keymap::option_label("camera_distance", "farther");
    for (const options::Option &o : options::kAll)
        if (o.place == options::Place::more) v.more_rows.push_back({o.label, o.choices[0].label, o.choices[0].live});
    quickmenu::Picture picture;
    for (const bool before : {false, true}) {
        for (const auto &[w, h] : {std::pair{640, 480}, std::pair{960, 720}, std::pair{1920, 1080}}) {
            quickmenu::Menu menu;
            menu.open(before);
            menu.draw(w, h, v, picture);
            const std::string name = std::string(before ? "before" : "game") + std::to_string(h);
            check(picture.width <= w && picture.height <= h, name + " fits");
            if (argc > 1) save(argv[1], name.c_str(), picture);
            // walk to "More settings", change a row, come back
            for (int i = 0; menu.option_row() < 0 && i < 20; ++i) {
                if (menu.choose() == quickmenu::Command::none && menu.option_row() == 0) break;
                menu.open(before);
                for (int n = 0; n <= i; ++n) menu.move(1);
            }
            check(menu.option_row() == 0 && menu.side() == quickmenu::Command::option, name + " more settings");
            menu.draw(w, h, v, picture);
            check(picture.width <= w && picture.height <= h, name + " more fits");
            if (argc > 1) save(argv[1], (name + "more").c_str(), picture);
            menu.move(-1);
            check(menu.choose() == quickmenu::Command::none && menu.option_row() < 0 && menu.is_open(), name + " back");
        }
    }
    // the speed in the corner: small, inside the window, at the top right
    for (const auto &[w, h] : {std::pair{640, 480}, std::pair{1920, 1080}, std::pair{3840, 2160}}) {
        quickmenu::Menu::draw_speed(w, h, "60 / 60", picture);
        check(picture.x + picture.width <= w && picture.x > w * 2 / 3 && picture.y < h / 20 && picture.height < h / 8, "speed at " + std::to_string(h));
        if (argc > 1) save(argv[1], ("speed" + std::to_string(h)).c_str(), picture);
    }
    std::printf("%d values, %d failures\n", values, failures);
    return failures != 0;
}
