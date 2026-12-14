#include <cstring>
#include <iostream>
#include <string_view>

extern "C" {
#include "health.h"
}

namespace {

// Honest, machine-readable status for the C++ shell. The production network
// RTK engine does not exist yet: research network-IAR/VRS code lives in the
// Python research packages, and this binary remains a health/status shell.
// Claiming otherwise would fabricate an operational capability.
void PrintStatusJson() {
  std::cout << "{\n"
            << "  \"service\": \"nrtk-engine\",\n"
            << "  \"version\": \"0.1.0\",\n"
            << "  \"health\": \"" << nrtk_engine_status() << "\",\n"
            << "  \"maturity\": \"STUB\",\n"
            << "  \"gnss_processing_implemented\": false,\n"
            << "  \"operational_vrs_permitted\": false,\n"
            << "  \"operational_approved\": false,\n"
            << "  \"note\": \"Research network-IAR/VRS implementations live in "
               "research/vrs_generator and research/network_rtk (Python); "
               "no operational NRTK engine is implemented in this binary.\"\n"
            << "}\n";
}

}  // namespace

int main(int argc, char **argv) {
  if (argc == 2 && std::string_view(argv[1]) == "--version") {
    std::cout << "nrtk-engine 0.1.0\n";
    return 0;
  }
  if (argc == 2 && std::string_view(argv[1]) == "--status") {
    PrintStatusJson();
    return 0;
  }
  std::cout << "nrtk-engine health: " << nrtk_engine_status() << '\n';
  std::cout << "Phase 1 foundation only; no GNSS processing is implemented in this binary.\n";
  return argc > 1 && std::strcmp(argv[1], "--health") != 0 ? 2 : 0;
}
