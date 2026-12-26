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
    constexpr int32 Warm=24,Frames=72,Span=Warm+Frames;
    const int32 Rank=TourTick/Span;
    const int32 Frame=TourTick%Span-Warm;
    ++TourTick;
    if(Rank>=DzHabitat::Count){
        if(TourTick==DzHabitat::Count*Span+24){
            UE_LOG(LogTemp,Display,TEXT("ForgeFilm complete frames=720"));
            FPlatformMisc::RequestExit(false);
        }
        return;
    }
    const FString Folder=FPaths::ConvertRelativePathToFull(FPaths::ProjectSavedDir()/TEXT("Biomes"));
    static TWeakObjectPtr<UProceduralMeshComponent> Dummy,Exhibit;
    if(!TourEye.IsValid()){
        IFileManager::Get().MakeDirectory(*Folder,true);
        TourEye=GetWorld()->SpawnActor<ACameraActor>();
        if(!TourEye.IsValid()){FPlatformMisc::RequestExit(false);return;}
        TourEye->GetCameraComponent()->SetFieldOfView(37.f);
        PC->SetViewTarget(TourEye.Get());
        for(auto* Target:{&Dummy,&Exhibit}){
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
        for(int R:{4,5}){
            auto Result=DzExpedition::make(Bag,K,R,[&](SurvivalInventory::Item Product){return TestPack.Add(Product,1)==1;});
            if(Result!=DzExpedition::Result::Done || !Kit.EquipTo(TestPack,0,R==4?SurvivalEquipment::Slot::Weapon:SurvivalEquipment::Slot::Chest)){
                FPlatformMisc::RequestExit(false);return;
            }
        }
        auto Profile=AvatarStyle();
        Profile.Value[SurvivalAvatar::Body]=1;
        Profile.Value[SurvivalAvatar::Height]=5;
        Profile.Value[SurvivalAvatar::Tunic]=4;
        Profile.Worn[1]=true;
        Profile.Worn[2]=true;
        Profile.Worn[3]=true;
        if(!SurvivalAvatar::Rebuild(*Dummy.Get(),Profile)){FPlatformMisc::RequestExit(false);return;}
        DzForge::Armour(*Dummy.Get(),4,Kit.Get(1),Profile);
        DzForge::Weapon(*Exhibit.Get(),0,Kit.Get(6));
        UE_LOG(LogTemp,Display,TEXT("ForgeFilm rank=%d damage=%d guard=%d pair=%d"),Rank,int(DzCombat::Stats(Kit.Get(6)).Damage),100-Kit.Absorb(100),SurvivalInventory::PairPercent(Kit.Get(6)));
    }
    const double T=FMath::Max(Frame,0)/double(Frames-1);
    const double Ease=T*T*(3.-2.*T);
    const bool LongHaft=Rank==2 || Rank==7;
    const double Range=(LongHaft?466.:393.)-Ease*34.;
    const auto Focus=Base+FVector(0,0,LongHaft?100.:119.);
    const auto Eye=Focus+FVector(Range,0,13.);
    TourEye->SetActorLocationAndRotation(Eye,(Focus-Eye).Rotation());
    Dummy->SetWorldLocationAndRotation(Base+FVector(0,33,0),FRotator(0,-32.+64.*Ease,0));
    Exhibit->SetWorldLocationAndRotation(Base+FVector(0,-62,LongHaft?74.:94.),FRotator(0,42.-84.*Ease,6.-12.*Ease));
    if(Frame>=0){
        const FString File=Folder/FString::Printf(TEXT("grove%04d.png"),Rank*Frames+Frame);
        FScreenshotRequest::RequestScreenshot(File,false,false);
    }
}
