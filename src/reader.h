#include <atomic>
#include <thread>
#include <condition_variable>
#include <mutex>
#include <array>
#include <deque>
#pragma comment(lib,"onecore.lib")

struct Pages {
    WIN32_MEMORY_RANGE_ENTRY parts[3];
};
class Reader {
    std::mutex lock;
    std::condition_variable ready;
    std::deque<Pages> pending;
    std::thread workers[4];
    bool stop=false;
    void serve(){
        for(;;){
            Pages pages;
            {
                std::unique_lock<std::mutex> guard(lock);
                ready.wait(guard,[this]{return stop||!pending.empty();});
                if(stop && pending.empty())return;
                pages=pending.front();
                pending.pop_front();
            }
            if(!PrefetchVirtualMemory(GetCurrentProcess(),3,pages.parts,0))errors++;
            issued++;
        }
    }
public:
    std::atomic<int> issued{0},errors{0};
    void start(){
        for(auto &worker:workers)worker=std::thread(&Reader::serve,this);
    }
    void submit(Pages pages,bool urgent){
        std::lock_guard<std::mutex> guard(lock);
        if(pending.size()>=24){
            if(!urgent)return;
            pending.pop_back();
        }
        if(urgent)pending.push_front(pages);
        else pending.push_back(pages);
        ready.notify_one();
    }
    void finish(){
        {
            std::lock_guard<std::mutex> guard(lock);
            stop=true;
        }
        ready.notify_all();
        for(auto &worker:workers)if(worker.joinable())worker.join();
    }
    ~Reader(){finish();}
};
Reader reader;
