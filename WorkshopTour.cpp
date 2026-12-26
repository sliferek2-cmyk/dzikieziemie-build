#include "SurvivalCharacter.h"
#include "SurvivalSceneryActor.h"
#include "SurvivalInventoryComponent.h"
#include "SurvivalValleyModel.h"
#include "GameFramework/CharacterMovementComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

// Isolated movie fixture only. No replacement HUD, inventory, terrain or recipe logic.
void ASurvivalCharacter::BiomeTour(float Dt){
    auto* PC=Cast<APlayerController>(Controller);
    if(!PC || !Valley.IsValid() || !bStyleStarted || !Inventory || !Vitals)return;
    if(bStartingStyle){EnterWorld();return;}
    const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Biomes"));
    const int FrameNo=TourTick++-50;
    if(FrameNo==-30){
        IFileManager::Get().MakeDirectory(*Folder,true);
        for(auto& RowItems:LocalGoods.stock)for(int& Amount:RowItems)Amount=4;
        PC->SetControlRotation(FRotator(-6,35,0));
    }
    if(FrameNo<0)return;
    if(FrameNo<40)MoveForward(.8f);
    if(FrameNo==40){Atlas=true;FieldInput();}
    // Accelerated trip around the northern ridges. Discovery runs in the regular Tick.
    if(FrameNo>=60 && FrameNo<240){
        constexpr double Route[][2]={{0,0},{5100,5100},{-13500,5100},{-13500,23100},{9000,32500},{22500,44200},
            {40500,38000},{36000,18000},{22500,5100},{22500,-12900}};
        const int J=(FrameNo-60)/20;
        const double Blend=((FrameNo-60)%20+1)/20.;
        const double North=Route[J][0]*(1.-Blend)+Route[J+1][0]*Blend;
        const double East=Route[J][1]*(1.-Blend)+Route[J+1][1]*Blend;
        PC->SetControlRotation(FVector(Route[J+1][0]-Route[J][0],Route[J+1][1]-Route[J][1],0).Rotation());
        SetActorLocation(Valley->ValleyOrigin+FVector(North,East,DzValley::SurfaceZ(North,East)+98.),false,nullptr,ETeleportType::TeleportPhysics);
    }
    if(FrameNo==52 || FrameNo==252)UE_LOG(LogTemp,Display,TEXT("WorkshopFilm chart=%d frame=%d"),Exploration.known,FrameNo);
    if(FrameNo>=270 && FrameNo<570){
        const int Scene=(FrameNo-270)/100;
        const int Phase=(FrameNo-270)%100;
        constexpr int Ranks[]={2,6,4};
        if(!Phase){
            Workshop=true;RecipeRank=Ranks[Scene];RecipeChoice=Scene;WorkshopNote.Reset();
        }
        if(Phase==54){
            const int K=DzHabitat::Order[RecipeRank];
            const auto Product=static_cast<ESurvivalItem>(DzExpedition::Products[K][Scene]);
            const int Before=Inventory->CountItem(Product);
            MakeRegional();
            UE_LOG(LogTemp,Display,TEXT("WorkshopFilm recipe=%d biome=%d item=%d added=%d"),Scene,K,int(Product),Inventory->CountItem(Product)-Before);
        }
    }
    if(FrameNo==570){Workshop=false;Atlas=false;FieldInput();ToggleInventory();}
    if(FrameNo<640){
        const FString File=Folder/FString::Printf(TEXT("grove%04d.png"),FrameNo);
        FScreenshotRequest::RequestScreenshot(File,false,false);
    }
    if(FrameNo==658){UE_LOG(LogTemp,Display,TEXT("WorkshopFilm complete"));FPlatformMisc::RequestExit(false);}
}
