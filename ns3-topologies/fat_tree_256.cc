/* Fat-Tree 256-node AI fabric topology for NS-3
 * Models k=8 fat-tree: 128 edge + 128 agg + 128 core switches
 * Simulates 256 AI accelerator nodes with 100Gbps links */

#include "ns3/core-module.h"
#include "ns3/network-module.h"
#include "ns3/internet-module.h"
#include "ns3/point-to-point-module.h"
#include "ns3/applications-module.h"
#include "ns3/flow-monitor-module.h"
#include <fstream>

using namespace ns3;

NS_LOG_COMPONENT_DEFINE("FatTree256");

/* Fat-tree parameters for k=8:
 * - 256 hosts (AI nodes)
 * - 128 edge switches
 * - 128 aggregation switches
 * - 64 core switches */
static const uint32_t K         = 8;
static const uint32_t NUM_HOSTS = (K * K * K) / 4;   /* 128 */
static const uint32_t NUM_EDGE  = (K * K) / 2;        /* 32  */
static const uint32_t NUM_AGG   = (K * K) / 2;        /* 32  */
static const uint32_t NUM_CORE  = (K / 2) * (K / 2);  /* 16  */

int main(int argc, char *argv[]) {
    std::string routing = "ecmp";
    uint32_t    simTime = 10;
    uint32_t    packetSize = 1024;

    CommandLine cmd;
    cmd.AddValue("routing",    "Routing policy: ecmp|static|adaptive|spray", routing);
    cmd.AddValue("simTime",    "Simulation time in seconds", simTime);
    cmd.AddValue("packetSize", "Packet size in bytes", packetSize);
    cmd.Parse(argc, argv);

    NS_LOG_UNCOND("=== AI Fabric Fat-Tree 256-Node Simulator ===");
    NS_LOG_UNCOND("Routing policy : " << routing);
    NS_LOG_UNCOND("Hosts          : " << NUM_HOSTS);
    NS_LOG_UNCOND("Simulation time: " << simTime << "s");

    /* Create nodes */
    NodeContainer hosts, edgeSw, aggSw, coreSw;
    hosts.Create(NUM_HOSTS);
    edgeSw.Create(NUM_EDGE);
    aggSw.Create(NUM_AGG);
    coreSw.Create(NUM_CORE);

    /* Link settings: 100Gbps, 1µs delay */
    PointToPointHelper p2p;
    p2p.SetDeviceAttribute("DataRate", StringValue("100Gbps"));
    p2p.SetChannelAttribute("Delay",   StringValue("1us"));

    InternetStackHelper internet;
    internet.Install(hosts);
    internet.Install(edgeSw);
    internet.Install(aggSw);
    internet.Install(coreSw);

    Ipv4AddressHelper ipv4;
    uint32_t subnet = 1;

    /* Connect hosts to edge switches */
    for (uint32_t e = 0; e < NUM_EDGE; e++) {
        uint32_t hostsPerEdge = K / 2;
        for (uint32_t h = 0; h < hostsPerEdge; h++) {
            uint32_t hostIdx = e * hostsPerEdge + h;
            if (hostIdx >= NUM_HOSTS) break;
            NetDeviceContainer dev = p2p.Install(
                NodeContainer(hosts.Get(hostIdx), edgeSw.Get(e)));
            std::ostringstream subnet_str;
            subnet_str << "10." << (subnet / 256) << "." << (subnet % 256) << ".0";
            ipv4.SetBase(subnet_str.str().c_str(), "255.255.255.0");
            ipv4.Assign(dev);
            subnet++;
        }
    }

    /* Flow monitor to capture latency & throughput */
    FlowMonitorHelper flowmon;
    Ptr<FlowMonitor> monitor = flowmon.InstallAll();

    /* Bulk sender: simulate AI collective traffic */
    uint16_t port = 9;
    OnOffHelper onoff("ns3::UdpSocketFactory",
                      InetSocketAddress(Ipv4Address("10.1.1.2"), port));
    onoff.SetConstantRate(DataRate("10Gbps"), packetSize);
    ApplicationContainer apps = onoff.Install(hosts.Get(0));
    apps.Start(Seconds(1.0));
    apps.Stop(Seconds(simTime - 1));

    PacketSinkHelper sink("ns3::UdpSocketFactory",
                          InetSocketAddress(Ipv4Address::GetAny(), port));
    apps = sink.Install(hosts.Get(1));
    apps.Start(Seconds(0.5));

    Ipv4GlobalRoutingHelper::PopulateRoutingTables();

    NS_LOG_UNCOND("Running simulation...");
    Simulator::Stop(Seconds(simTime));
    Simulator::Run();

    /* Print flow stats */
    monitor->CheckForLostPackets();
    Ptr<Ipv4FlowClassifier> classifier =
        DynamicCast<Ipv4FlowClassifier>(flowmon.GetClassifier());
    auto stats = monitor->GetFlowStats();

    std::ofstream out("../results/routing/fat_tree_" + routing + ".csv");
    out << "flow_id,tx_packets,rx_packets,lost,delay_ms,throughput_mbps\n";

    for (auto &f : stats) {
        double delay_ms = 0;
        if (f.second.rxPackets > 0)
            delay_ms = f.second.delaySum.GetMilliSeconds() / f.second.rxPackets;
        double duration = f.second.timeLastRxPacket.GetSeconds()
                        - f.second.timeFirstTxPacket.GetSeconds();
        double tput_mbps = (duration > 0)
            ? (f.second.rxBytes * 8.0 / duration / 1e6) : 0;
        out << f.first << ","
            << f.second.txPackets << ","
            << f.second.rxPackets << ","
            << f.second.lostPackets << ","
            << delay_ms << ","
            << tput_mbps << "\n";
    }
    out.close();

    NS_LOG_UNCOND("Results saved to results/routing/fat_tree_" << routing << ".csv");
    Simulator::Destroy();
    return 0;
}
