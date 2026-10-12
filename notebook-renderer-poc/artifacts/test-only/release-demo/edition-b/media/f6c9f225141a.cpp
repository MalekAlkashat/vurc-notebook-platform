// TEST ONLY: synthetic source; not a competition robot program.
#include <array>
#include <cstddef>

struct Sample {
    double seconds;
    double target;
};

constexpr std::array<Sample, 5> samples{{
    {0.0, 0.0},
    {0.5, 0.25},
    {1.0, 0.50},
    {1.5, 0.75},
    {2.0, 1.00}
}};

double clamp_target(double requested) {
    if (requested < 0.0) return 0.0;
    if (requested > 1.0) return 1.0;
    return requested;
}

int main() {
    double last = 0.0;
    for (const auto& sample : samples) {
        last = clamp_target(sample.target);
    }
    return last == 1.0 ? 0 : 1;
}
