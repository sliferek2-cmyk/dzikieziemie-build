#include "SurvivalCharacter.h"
#include "SurvivalSceneryActor.h"
#include "SurvivalForgeView.h"
#include "SurvivalAvatarView.h"
#include "SurvivalExpedition.h"
#include "SurvivalEquipmentModel.h"
#include "SurvivalCombatModel.h"
#include "Camera/CameraActor.h"
#include "Camera/CameraComponent.h"
#include "ProceduralMeshComponent.h"
#include "GameFramework/PlayerController.h"
#include "Engine/World.h"
#include "HAL/FileManager.h"
#include "HAL/PlatformMisc.h"
#include "Misc/Paths.h"
#include "UnrealClient.h"

// QA turntable. Use the same outfit, recipe, avatar and mesh builders as the game.
void ASurvivalCharacter::BiomeTour(float Dt){
    auto* PC=Cast<APlayerController>(Controller);
    if(!PC || !Valley.IsValid() || !bStyleStarted)return;
    if(bStartingStyle){EnterWorld();return;}
    constexpr int32 Warm=24,Frames=48,Span=Warm+Frames;
    const int32 Rank=TourTick/Span;
    const int32 Frame=TourTick%Span-Warm;
    ++TourTick;
    if(Rank>=DzHabitat::Count){
        if(TourTick==DzHabitat::Count*Span+24){
            UE_LOG(LogTemp,Display,TEXT("Archer complete frames=480"));
            FPlatformMisc::RequestExit(false);
        }
        return;
    }
    const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Biomes"));
    static TWeakObjectPtr<UProceduralMeshComponent> Dummy,Exhibit,Pointed;
    if(!TourEye.IsValid()){
        IFileManager::Get().MakeDirectory(*Folder,true);
        TourEye=GetWorld()->SpawnActor<ACameraActor>();
        if(!TourEye.IsValid()){FPlatformMisc::RequestExit(false);return;}
        TourEye->GetCameraComponent()->SetFieldOfView(37.f);
        PC->SetViewTarget(TourEye.Get());
        for(auto* Target:{&Dummy,&Exhibit,&Pointed}){
            auto* Surface=NewObject<UProceduralMeshComponent>(Valley.Get());
            Surface->SetCollisionEnabled(ECollisionEnabled::NoCollision);
            Surface->RegisterComponent();
            *Target=Surface;
        }
    }
    const int K=DzHabitat::Order[Rank];
    const auto Site=DzHabitat::Centre(K);
    const auto Base=Valley->ValleyOrigin+FVector(Site.x,Site.y,DzValley::SurfaceZ(Site.x,Site.y)+115.);
    if(Frame==-Warm){
        DzLoot::Bag Bag;
        for(int& Qty:Bag.stock[K])Qty=8;
        SurvivalInventory::Model TestPack;
        SurvivalEquipment::Outfit Kit;
        for(int R:{6}){
            auto Result=DzExpedition::make(Bag,K,R,[&](SurvivalInventory::Item Product){return TestPack.Add(Product,1)==1;});
            if(Result!=DzExpedition::Result::Done || !Kit.EquipTo(TestPack,0,SurvivalEquipment::Slot::Weapon)){
                FPlatformMisc::RequestExit(false);return;
            }
        }
        const int Tier=SurvivalInventory::BowRank(Kit.Get(6));
        if(Tier!=Rank){FPlatformMisc::RequestExit(false);return;}
        DzForge::Archery(*Dummy.Get(),0,Tier,DzForge::ArchPart::Strung);
        DzForge::Archery(*Exhibit.Get(),0,Tier,DzForge::ArchPart::Case);
        DzForge::Archery(*Pointed.Get(),0,Tier,DzForge::ArchPart::Shaft);
        Exhibit->SetWorldScale3D(FVector(1.48));
        Pointed->SetWorldScale3D(FVector(1.62));
        UE_LOG(LogTemp,Display,TEXT("Archer tier=%d dmg=%d speed=%d bonus=%d"),Rank,int(DzCombat::Stats(Kit.Get(6)).Damage),int(DzCombat::Speed(Kit.Get(6),1.f)/100.f),SurvivalInventory::DrawBonus(Kit.Get(6)));
    }
    const double T=FMath::Max(Frame,0)/double(Frames-1);
    const double Ease=T*T*(3.-2.*T);
    const auto Focus=Base+FVector(0,0,97);
    const auto Eye=Focus+FVector(470.-Ease*22.,0,8.);
    TourEye->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
    Dummy->SetWorldLocationAndRotation(Focus+FVector(0,69,0),FRotator(0,48.+60.*Ease,-14.));
    Exhibit->SetWorldLocationAndRotation(Focus+FVector(0,-1,-15),FRotator(0,-30.+60.*Ease,10.));
    Pointed->SetWorldLocationAndRotation(Focus+FVector(0,-61,-62),FRotator(74.,-90.,40.+120.*Ease));
    if(Frame>=0){
        const FString File=Folder/FString::Printf(TEXT("grove%04d.png"),Rank*Frames+Frame);
        FScreenshotRequest::RequestScreenshot(File,false,false);
    }
}
